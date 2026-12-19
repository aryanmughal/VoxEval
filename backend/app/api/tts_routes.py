
from uuid import UUID  # Import validated audio identifiers

from fastapi import APIRouter, HTTPException  # Import REST API components

from fastapi.responses import FileResponse  # Import audio file responses

from backend.app.core.config import settings  # Import application settings

from backend.app.schemas.tts import (
    TTSRequest,
    TTSResponse,
)  # Import TTS request and response schemas

from backend.app.services.piper_service import (
    piper_service,
    PiperServiceError,
    TTSValidationError,
)  # Import the reusable Piper service


router = APIRouter(
    prefix="/api/v1/tts",
    tags=["Text-to-Speech"],
)  # Create the TTS API router


@router.get("/models")
def get_tts_models():

    return {
        "success": True,
        "engine": "piper",
        "default_voice": settings.tts_model,
        "available_voices": [settings.tts_model],
        "device": "cpu",
        "output_format": "wav",
        "max_text_length": min(
            settings.tts_max_text_length,
            2000,
        ),
        "speed_range": {
        "minimum": 0.5,
        "maximum": 2.0,
        "default": settings.tts_default_speed,
        },  # Report the configured speaking speed
        "volume_range": {
        "minimum": 0.1,
        "maximum": 1.0,
        "default": settings.tts_default_volume,
        },  # Report the configured speech volume
    }  # Return the configured voice and synthesis controls


@router.get("/status")
def get_tts_status():

    return {
        "success": True,
        **piper_service.get_status(),
    }  # Return model availability and initialization status


@router.post(
    "/synthesize",
    response_model=TTSResponse,
    status_code=201,
)
def synthesize_speech(request: TTSRequest):

    try:

        return piper_service.synthesize(
            request
        )  # Generate speech using the reusable Piper service

    except TTSValidationError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc  # Return invalid request information

    except PiperServiceError as exc:

        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc  # Return speech synthesis service failures


@router.get("/audio/{audio_id}")
def get_generated_audio(audio_id: UUID):

    try:

        audio_path = piper_service.get_audio_path(
            audio_id
        )  # Locate the requested generated speech

    except FileNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail="Generated audio was not found.",
        ) from exc  # Return missing audio information

    return FileResponse(
        path=audio_path,
        media_type="audio/wav",
        filename=audio_path.name,
        content_disposition_type="inline",
    )  # Return generated speech for browser playback
