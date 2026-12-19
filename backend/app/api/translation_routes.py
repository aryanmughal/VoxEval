"""Two-way conversation interpreter endpoints used by the mobile app."""
import base64
import binascii
import io

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.datastructures import UploadFile as StarletteUpload

from backend.app.api.speech_routes import transcribe_audio
from backend.app.core.config import settings
from backend.app.services.translation_service import (
    SARVAM_LANGUAGES,
    TranslationError,
    _is_plain_model,
    language_name,
    translate_text,
)

router = APIRouter(prefix='/api/v1/translate', tags=['Conversation translation'])

LANGUAGE_CODE = r'^[a-z]{2,3}$'
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # Matches the speech upload limit


class TextTurn(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=2000)
    language_a: str = Field(pattern=LANGUAGE_CODE)
    language_b: str = Field(pattern=LANGUAGE_CODE)
    source_language: str | None = Field(default=None, pattern=LANGUAGE_CODE)

    @model_validator(mode='after')
    def check_pair(self):
        if self.language_a == self.language_b:
            raise ValueError('Select two different languages.')
        if self.source_language is not None and self.source_language not in (self.language_a, self.language_b):
            raise ValueError('Source language must be one of the selected languages.')
        return self


class SpeechBase64Turn(BaseModel):
    """JSON transport for audio. Used by the mobile app, which avoids multipart uploads from React Native."""
    model_config = ConfigDict(extra='forbid')
    audio_base64: str = Field(min_length=4, max_length=34_000_000)
    file_extension: str = Field(default='m4a', pattern=r'^[a-z0-9]{2,4}$')
    language_a: str = Field(pattern=LANGUAGE_CODE)
    language_b: str = Field(pattern=LANGUAGE_CODE)

    @model_validator(mode='after')
    def check_pair(self):
        if self.language_a == self.language_b:
            raise ValueError('Select two different languages.')
        return self


def _check_pair(language_a, language_b):
    if language_a == language_b:
        raise HTTPException(422, 'Select two different languages.')


def _check_supported(*codes):
    """Non-Sarvam languages (e.g. Chinese) fall back to the general chat model in translate_text,
    so this check is now a no-op.  Kept for forward-compatibility."""
    pass


# Script hints steer Whisper toward the native script; without them Hindi is often written in Urdu or Latin letters.
SCRIPT_PROMPTS = {
    'en': 'This is English speech.',
    'hi': 'यह हिंदी भाषा में है।',
    'mr': 'हे मराठी भाषेत आहे।',
    'bn': 'এটি বাংলা ভাষায়।',
    'ta': 'இது தமிழ் மொழியில் உள்ளது.',
    'te': 'ఇది తెలుగు భాషలో ఉంది.',
    'gu': 'આ ગુજરાતી ભાષામાં છે.',
    'kn': 'ಇದು ಕನ್ನಡ ಭಾಷೆಯಲ್ಲಿದೆ.',
    'ml': 'ഇത് മലയാളത്തിലാണ്.',
    'pa': 'ਇਹ ਪੰਜਾਬੀ ਭਾਸ਼ਾ ਵਿੱਚ ਹੈ।',
    'ur': 'یہ اردو زبان میں ہے۔',
    'zh': '这是普通话。',
}


async def _translate_audio(audio_bytes, filename, language_a, language_b):
    """Detect the spoken language within the selected pair, transcribe in that language, and translate."""
    _check_supported(language_a, language_b)

    def fresh_upload():  # The speech route closes its upload, so each Whisper pass gets a new one
        return StarletteUpload(io.BytesIO(audio_bytes), filename=filename)

    first = await transcribe_audio(file=fresh_upload(), language=None, word_timestamps=False)  # Unrestricted detection
    data = first.model_dump() if hasattr(first, 'model_dump') else first
    if not data.get('speech_detected') or not (data.get('transcript') or '').strip():
        raise HTTPException(422, 'No speech detected. Speak closer to the microphone and try again.')
    # Restrict detection to the selected pair.  Whisper's top-1 guess is the most reliable
    # signal: if it already names one of the two chosen languages, trust it without further
    # probability checks.  Bengali and similar scripts can score <5% in the top-10 list even
    # when Whisper identifies them correctly as the top-1 language.
    first_lang = data.get('language')
    probabilities = data.get('language_probabilities') or {}
    scores = {code: float(probabilities.get(code, 0.0)) for code in (language_a, language_b)}
    if first_lang in (language_a, language_b):
        detected = first_lang
    else:
        detected = max(scores, key=scores.get)
        if scores[detected] < 0.01:
            raise HTTPException(422, f'Heard speech, but not in {language_name(language_a)} or {language_name(language_b)}. Speak in one of the selected languages.')
    # Second pass: transcribe in the chosen language with a script hint, so the transcript matches the language.
    second = await transcribe_audio(file=fresh_upload(), language=detected, word_timestamps=False, initial_prompt=SCRIPT_PROMPTS.get(detected))
    data = second.model_dump() if hasattr(second, 'model_dump') else second
    transcript = (data.get('transcript') or '').strip()
    if not transcript:
        raise HTTPException(422, 'No speech detected. Speak closer to the microphone and try again.')
    try:
        result = await translate_text(transcript, language_a, language_b, source_language=detected)
    except TranslationError as exc:
        raise HTTPException(503, str(exc)) from exc
    return {
        'transcript': transcript,
        'detected_language': detected,
        'language_probability': scores[detected],
        'translation': result['translation'],
        'source_language': result['source_language'],
        'target_language': result['target_language'],
        'model': result['model'],
        'total_processing_seconds': (data.get('metrics') or {}).get('total_processing_seconds'),
        'limitation': result['limitation'],
    }


@router.post('/text')
async def translate_text_turn(request: TextTurn):
    _check_supported(request.language_a, request.language_b)
    try:
        result = await translate_text(request.text, request.language_a, request.language_b, request.source_language)
    except TranslationError as exc:
        raise HTTPException(503, str(exc)) from exc
    return {'original': request.text, **result}


@router.post('/speech')
async def translate_speech_turn(
    file: UploadFile = File(...),
    language_a: str = Form(..., pattern=LANGUAGE_CODE),
    language_b: str = Form(..., pattern=LANGUAGE_CODE),
):
    _check_pair(language_a, language_b)
    audio = await file.read(MAX_AUDIO_BYTES + 1)
    await file.close()
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(413, 'Audio exceeds the 25 MiB limit.')
    return await _translate_audio(audio, file.filename or 'utterance.m4a', language_a, language_b)


@router.post('/speech-base64')
async def translate_speech_base64_turn(request: SpeechBase64Turn):
    """Same as /speech, with audio sent as base64 inside JSON."""
    try:
        data = base64.b64decode(request.audio_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, 'audio_base64 is not valid base64.') from exc
    if not data:
        raise HTTPException(422, 'Audio is empty.')
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, 'Audio exceeds the 25 MiB limit.')
    return await _translate_audio(data, f'utterance.{request.file_extension}', request.language_a, request.language_b)
