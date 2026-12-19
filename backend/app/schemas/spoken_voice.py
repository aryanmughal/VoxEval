
from pydantic import BaseModel, Field  # Import schema validation components

from backend.app.schemas.voice import VoiceResponse  # Import the existing ASR–LLM response

from backend.app.schemas.tts import TTSResponse  # Import the existing TTS response


class SpokenVoiceMetrics(BaseModel):

    asr_seconds: float = Field(ge=0)  # Measure speech recognition processing

    llm_seconds: float = Field(ge=0)  # Measure conversational response processing

    tts_seconds: float = Field(ge=0)  # Measure speech synthesis processing

    end_to_end_seconds: float = Field(ge=0)  # Measure the complete service pipeline

    asr_real_time_factor: float = Field(ge=0)  # Record speech recognition efficiency

    tts_real_time_factor: float | None = Field(
        default=None,
        ge=0,
    )  # Record speech synthesis efficiency when available

    response_audio_duration_seconds: float | None = Field(
        default=None,
        gt=0,
    )  # Record generated response audio duration

    llm_tokens_per_second: float = Field(ge=0)  # Record LLM generation throughput


class SpokenVoiceResponse(BaseModel):

    success: bool = True  # Indicate successful conversational processing

    conversation_id: str  # Identify the existing conversation

    voice: VoiceResponse  # Preserve the complete ASR–LLM response

    tts: TTSResponse | None = None  # Include generated speech when available

    audio_available: bool  # Indicate whether response audio was generated

    tts_error: str | None = None  # Preserve speech synthesis failure information

    metrics: SpokenVoiceMetrics  # Include unified pipeline measurements
