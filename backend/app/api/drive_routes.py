"""Local, versioned experiments with explicit provenance and non-scoring failures."""
import io
from typing import Literal
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile as MemoryFile

from backend.app.api.benchmark_routes import now, records, store
from backend.app.api.speech_routes import transcribe_audio
from backend.app.core.config import settings
from backend.app.schemas.tts import TTSRequest
from backend.app.services.drive_audio import MAX_BYTES, variants
from backend.app.services.drive_cases import CASES
from backend.app.services.drive_service import PROTOCOL, ModelFailure, run_pair
from backend.app.services.piper_service import PiperServiceError, piper_service

router = APIRouter(prefix="/api/v1/drive", tags=["Drive Lab"])
Engine = Literal["rules", "ollama"]


class Pair(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: str = Field(min_length=1, max_length=60)
    engine: Engine = "rules"
    transcript: str = Field(max_length=600)
    model: str | None = Field(default=None, max_length=100)


def lookup(case_id):
    if case_id not in CASES:
        raise HTTPException(404, "Unknown drive scenario.")
    return CASES[case_id]


async def installed():
    try:
        async with httpx.AsyncClient(timeout=4) as client:
            res = await client.get(settings.ollama_base_url.rstrip("/") + "/api/tags")
            res.raise_for_status()
            return [item["name"] for item in res.json()["models"]]
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return []


@router.get("/cases")
async def scenarios():
    return dict(protocol=PROTOCOL, cases=list(CASES.values()), models=await installed(),
                default_model=settings.ollama_model, whisper=settings.whisper_model)


async def execute(case, engine, observations, metadata, model):
    if engine == "ollama" and (model or settings.ollama_model) not in await installed():
        raise HTTPException(503, "Start Ollama and select an installed model, or use Rules.")
    try:
        run = await run_pair(case, engine, observations, metadata, model)
    except ModelFailure as exc:
        raise HTTPException(502, str(exc)) from exc
    run.update(id=str(uuid4()), created_at=now())
    await run_in_threadpool(store, "drive", run)
    return run


@router.post("/compare")
async def compare(request: Pair):
    return await execute(lookup(request.case_id), request.engine, [("manual", request.transcript.strip())],
                         {"kind": "manual"}, request.model)


async def limited(upload):
    raw = await upload.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Maximum size is 6 MiB per WAV file.")
    return raw


def synthesize(text):
    response = piper_service.synthesize(TTSRequest(text=text))
    path = piper_service.get_audio_path(response.audio_id)
    try:
        return path.read_bytes()
    finally:
        # Only our own freshly generated temporary clip.
        path.unlink(missing_ok=True)


@router.post("/speech")
async def speech(case_id: str = Form(..., max_length=60), engine: Engine = Form("rules"),
                 source: Literal["piper", "recording"] = Form(...), snr: int = Form(10, ge=0, le=30),
                 model: str | None = Form(None, max_length=100), clip: UploadFile | None = File(None),
                 background: UploadFile | None = File(None)):
    case = lookup(case_id)
    if source == "piper":
        if clip is not None or case["language"] != "English":
            raise HTTPException(422, "The installed Piper voice supports English prompts only. Use a recording.")
        try:
            raw = await run_in_threadpool(synthesize, case["followup"])
        except (OSError, PiperServiceError) as error:
            raise HTTPException(503, "Piper is unavailable. Check the voice files or supply a WAV.") from error
    elif clip is not None:
        raw = await limited(clip)
    else:
        raise HTTPException(422, "Choose a recording of the second instruction.")
    noise = await limited(background) if background is not None else None
    try:
        clean, noisy, details = await run_in_threadpool(variants, raw, noise, snr)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    language = {"English": "en", "Hindi": "hi", "Hinglish": "auto"}[case["language"]]
    details.update(kind=source, voice=settings.tts_model if source == "piper" else None,
                   recognizer=settings.whisper_model, language_hint=language,
                   beam_size=settings.whisper_beam_size)
    observations = []
    for condition, audio in (("clean", clean), ("noisy", noisy)):
        file = MemoryFile(io.BytesIO(audio), filename=condition + ".wav")
        try:
            recognized = await transcribe_audio(file=file, language=language, word_timestamps=False, initial_prompt=None)
            observations.append((condition, recognized.transcript))
        finally:
            await file.close()
    return await execute(case, engine, observations, details, model)


@router.get("/runs")
def history():
    return [{k: row[k] for k in ("id", "created_at", "model", "case", "source")} for row in records("drive")]


@router.get("/runs/{run_id}")
def get_run(run_id: UUID):
    return records("drive", run_id)
