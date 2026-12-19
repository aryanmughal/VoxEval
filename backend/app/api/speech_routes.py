
import logging  # Import application error logging
import re  # Import language code validation

from pathlib import Path  # Import filesystem path handling
from tempfile import TemporaryDirectory  # Import temporary audio storage
from time import perf_counter  # Import performance timing

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)  # Import FastAPI upload and routing support

from starlette.concurrency import run_in_threadpool  # Import background thread execution

from backend.app.core.config import settings  # Import application configuration
from backend.app.schemas.speech import SpeechResponse  # Import transcription response schema

from backend.app.services.audio_service import (
    AudioProcessingError,
    AudioValidationError,
    audio_service,
)  # Import audio preprocessing services

from backend.app.services.whisper_service import (
    WhisperServiceError,
    whisper_service,
)  # Import speech recognition services


logger = logging.getLogger(__name__)  # Initialize application logging

router = APIRouter(
    prefix="/api/v1/speech",
    tags=["Speech Recognition"],
)  # Initialize speech recognition routes


@router.get("/models")
def get_speech_models():

    return {
        "configured_model": settings.whisper_model,
        "supported_model_sizes": [
            "tiny",
            "base",
            "small",
            "medium",
            "large-v3",
        ],
        "multilingual": True,
    }  # Return model configuration and supported model sizes


@router.get("/status")
def get_speech_status():

    return whisper_service.get_status()  # Return the current model status


@router.post(
    "/transcribe",
    response_model=SpeechResponse,
)
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str | None = Form(None),
    word_timestamps: bool = Form(True),
    initial_prompt: str | None = Form(None, max_length=300),
):

    try:

        filename = Path(
            file.filename or ""
        ).name  # Remove directory components from the filename

        if language is not None:

            language = language.strip().lower()  # Normalize the requested language

            if language in ("", "auto"):

                language = None  # Enable automatic language detection

            elif not re.fullmatch(
                r"[a-z]{2,3}",
                language,
            ):

                raise HTTPException(
                    status_code=422,
                    detail="Invalid language code.",
                )  # Reject malformed language codes

        extension = Path(
            filename
        ).suffix.lower()  # Retrieve the audio extension

        if extension not in audio_service.ALLOWED_EXTENSIONS:

            raise HTTPException(
                status_code=415,
                detail="Unsupported audio file format.",
            )  # Reject unsupported audio formats

        maximum_bytes = (
            settings.audio_max_upload_mb * 1024 * 1024
        )  # Calculate the configured upload limit

        with TemporaryDirectory(
            prefix="voxeval_audio_"
        ) as directory:

            input_path = (
                Path(directory) / f"input{extension}"
            )  # Create a temporary input path

            output_path = (
                Path(directory) / "processed.wav"
            )  # Create a temporary processed audio path

            total_bytes = 0  # Initialize uploaded byte counting

            with input_path.open("wb") as destination:

                while True:

                    chunk = await file.read(
                        1024 * 1024
                    )  # Read the upload in one MiB chunks

                    if not chunk:

                        break  # Finish reading the uploaded file

                    total_bytes += len(
                        chunk
                    )  # Update the uploaded byte count

                    if total_bytes > maximum_bytes:

                        raise HTTPException(
                            status_code=413,
                            detail="Audio file is too large.",
                        )  # Reject oversized uploads

                    destination.write(
                        chunk
                    )  # Save the audio chunk to temporary storage

            audio_service.validate_upload(
                filename,
                total_bytes,
            )  # Validate the completed upload

            def process_audio():

                started = perf_counter()  # Record audio preprocessing start time

                metadata = audio_service.preprocess(
                    input_path,
                    output_path,
                    filename,
                )  # Normalize and validate the uploaded audio

                preprocessing_seconds = (
                    perf_counter() - started
                )  # Calculate preprocessing duration

                return whisper_service.transcribe(
                    audio_path=output_path,
                    audio_metadata=metadata,
                    preprocessing_seconds=preprocessing_seconds,
                    language=language,
                    word_timestamps=word_timestamps,
                    initial_prompt=initial_prompt if isinstance(initial_prompt, str) else None,  # Direct Python callers omit the Form default
                )  # Execute speech recognition and construct the response

            return await run_in_threadpool(
                process_audio
            )  # Avoid blocking the asynchronous API event loop

    except AudioValidationError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc  # Return an invalid audio response

    except AudioProcessingError as exc:

        logger.exception("Audio processing failed.")  # Preserve diagnostic error information

        raise HTTPException(
            status_code=503,
            detail="Audio processing is unavailable.",
        ) from exc  # Return an audio processing failure response

    except WhisperServiceError as exc:

        logger.exception("Speech recognition failed.")  # Preserve diagnostic error information

        raise HTTPException(
            status_code=503,
            detail="Speech recognition is unavailable.",
        ) from exc  # Return a speech recognition failure response

    finally:

        await file.close()  # Release the uploaded file resources
