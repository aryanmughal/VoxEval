
from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)  # Import FastAPI request handling

from backend.app.api.speech_routes import (
    transcribe_audio,
)  # Reuse the existing audio transcription pipeline

from backend.app.repositories.conversation_repository import (
    conversation_repository,
)  # Import conversation existence verification

from backend.app.services.ollama_chat_service import (
    OllamaChatError,
)  # Import existing LLM inference errors

from backend.app.services.voice_service import (
    NoSpeechDetectedError,
    voice_service,
)  # Import voice conversation services

from backend.app.schemas.voice import (
    VoiceResponse,
)  # Import structured voice responses

from backend.app.core.config import settings  # Import configured TTS defaults

from backend.app.schemas.spoken_voice import SpokenVoiceResponse  # Import the unified response schema

from backend.app.services.spoken_voice_service import spoken_voice_service  # Import the spoken conversation service
router = APIRouter(
    prefix="/api/v1/voice",
    tags=["Voice Conversation"],
)  # Initialize voice conversation endpoints


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=VoiceResponse,
)
async def send_voice_message(
    conversation_id: str,
    file: UploadFile = File(...),
    language: str | None = Form(None),
    word_timestamps: bool = Form(True),
    temperature: float = Form(0.3, ge=0, le=2),
    max_tokens: int = Form(128, ge=1, le=4096),
):

    try:

        if conversation_repository.get_conversation(
            conversation_id
        ) is None:

            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )  # Reject unknown conversations before speech inference

        speech = await transcribe_audio(
            file=file,
            language=language,
            word_timestamps=word_timestamps,
        )  # Execute the existing speech recognition pipeline

        return await voice_service.respond(
            conversation_id=conversation_id,
            speech=speech,
            temperature=temperature,
            max_tokens=max_tokens,
        )  # Generate and persist the conversational LLM response

    except NoSpeechDetectedError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc  # Reject empty recognized speech

    except LookupError as exc:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        ) from exc  # Handle deleted or missing conversations

    except OllamaChatError as exc:

        raise HTTPException(
            status_code=502,
            detail="Conversational inference failed.",
        ) from exc  # Handle LLM inference failures

    except RuntimeError as exc:

        if "changed during inference" in str(exc):

            raise HTTPException(
                status_code=409,
                detail="Conversation changed during inference. Please retry.",
            ) from exc  # Handle concurrent conversation changes

        raise  # Preserve unexpected runtime errors

    finally:

        await file.close()  # Release uploaded audio resources

@router.post(
    "/conversations/{conversation_id}/spoken-messages",
    response_model=SpokenVoiceResponse,
)
async def send_spoken_voice_message(
    conversation_id: str,
    file: UploadFile = File(...),
    language: str | None = Form(None),
    word_timestamps: bool = Form(True),
    temperature: float = Form(0.3, ge=0, le=2),
    max_tokens: int = Form(128, ge=1, le=4096),
    speed: float = Form(
        settings.tts_default_speed,
        ge=0.5,
        le=2.0,
    ),
    volume: float = Form(
        settings.tts_default_volume,
        ge=0.1,
        le=1.0,
    ),
):

    try:

        if conversation_repository.get_conversation(
            conversation_id
        ) is None:

            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )  # Reject nonexistent conversations

        speech = await transcribe_audio(
            file=file,
            language=language,
            word_timestamps=word_timestamps,
        )  # Reuse existing audio preprocessing and recognition

        return await spoken_voice_service.respond(
            conversation_id=conversation_id,
            speech=speech,
            temperature=temperature,
            max_tokens=max_tokens,
            speed=speed,
            volume=volume,
        )  # Execute the complete ASR–LLM–TTS pipeline

    except NoSpeechDetectedError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc  # Reject audio without recognized speech

    except LookupError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc  # Handle missing conversations

    except OllamaChatError as exc:

        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc  # Handle conversational inference failures

    except RuntimeError as exc:

        if "changed during inference" in str(exc):

            raise HTTPException(
                status_code=409,
                detail=str(exc),
            ) from exc  # Handle concurrent conversation modifications

        raise  # Preserve unexpected runtime errors

    finally:

        await file.close()  # Release the uploaded audio resource
