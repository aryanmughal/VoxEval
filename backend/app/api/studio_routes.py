"""AI Conversation Studio helpers for the mobile app.

Chat, text-to-speech and evaluation already have endpoints (/conversations, /tts, /evaluations).
This module adds only what the phone needs and cannot do with multipart uploads: speech recognition from base64 audio.
"""
import base64
import binascii
import io

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from starlette.datastructures import UploadFile as StarletteUpload

from backend.app.api.speech_routes import transcribe_audio

router = APIRouter(prefix='/api/v1/studio', tags=['AI Conversation Studio'])
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # Matches the speech upload limit


class SpeechBase64Request(BaseModel):
    model_config = ConfigDict(extra='forbid')
    audio_base64: str = Field(min_length=4, max_length=34_000_000)
    file_extension: str = Field(default='m4a', pattern=r'^[a-z0-9]{2,4}$')
    language: str | None = Field(default=None, pattern=r'^[a-z]{2,3}$')  # None = automatic detection


@router.post('/speech-to-text')
async def speech_to_text(request: SpeechBase64Request):
    try:
        audio = base64.b64decode(request.audio_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, 'audio_base64 is not valid base64.') from exc
    if not audio:
        raise HTTPException(422, 'Audio is empty.')
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(413, 'Audio exceeds the 25 MiB limit.')
    upload = StarletteUpload(io.BytesIO(audio), filename=f'utterance.{request.file_extension}')
    result = await transcribe_audio(file=upload, language=request.language, word_timestamps=False)
    data = result.model_dump() if hasattr(result, 'model_dump') else result
    return {
        'transcript': (data.get('transcript') or '').strip(),
        'speech_detected': bool(data.get('speech_detected')),
        'language': data.get('language'),
        'language_probability': data.get('language_probability'),
        'total_processing_seconds': (data.get('metrics') or {}).get('total_processing_seconds'),
    }
