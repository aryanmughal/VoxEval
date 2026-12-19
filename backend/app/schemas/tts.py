
from uuid import UUID  # Import validated unique identifiers

from pydantic import BaseModel, ConfigDict, Field  # Import schema validation tools
from backend.app.core.config import settings  # Import configurable synthesis defaults

class TTSRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )  # Normalize text and reject unexpected request fields

    text: str = Field(
        min_length=1,
        max_length=2000,
    )  # Validate the text to be synthesized

    voice: str | None = Field(
        default=None,
        max_length=100,
    )  # Allow selection of the configured voice

    speed: float = Field(
    default=settings.tts_default_speed,
    ge=0.5,
    le=2.0,
    validate_default=True,
    )  # Use the configured default speaking speed

    volume: float = Field(
        default=settings.tts_default_volume,
        ge=0.1,
        le=1.0,
        validate_default=True,
    )  # Use the configured default speech volume

class TTSAudioMetadata(BaseModel):

    filename: str  # Store the generated audio filename

    format: str = "wav"  # Identify the generated audio format

    sample_rate: int = Field(gt=0)  # Store audio sampling frequency

    channels: int = Field(gt=0)  # Store audio channel count

    sample_width_bytes: int = Field(gt=0)  # Store PCM sample width

    frame_count: int = Field(gt=0)  # Store generated audio frame count

    duration_seconds: float = Field(gt=0)  # Store generated audio duration

    file_size_bytes: int = Field(gt=0)  # Store generated audio file size

    peak_amplitude: float = Field(ge=0, le=1)  # Store peak signal amplitude

    rms_amplitude: float = Field(gt=0, le=1)  # Store RMS signal amplitude

    sha256: str = Field(
        pattern=r"^[a-f0-9]{64}$"
    )  # Preserve audio integrity checksum


class TTSMetrics(BaseModel):

    model_load_seconds: float = Field(ge=0)  # Measure voice initialization latency

    synthesis_seconds: float = Field(gt=0)  # Measure speech synthesis latency

    total_processing_seconds: float = Field(gt=0)  # Measure service processing time

    real_time_factor: float = Field(gt=0)  # Measure synthesis relative to audio duration

    processing_speed: float = Field(gt=0)  # Measure speech generation speed

    input_characters: int = Field(gt=0)  # Record input text length

    input_words: int = Field(gt=0)  # Record whitespace-separated word count

    model_loaded_for_request: bool  # Identify whether initialization was required


class TTSResponse(BaseModel):

    success: bool = True  # Indicate successful speech synthesis

    audio_id: UUID  # Identify the generated audio file

    engine: str = "piper"  # Identify the speech synthesis engine

    voice: str  # Identify the selected voice model

    device: str = "cpu"  # Identify the inference device

    text: str  # Preserve the synthesized input text

    speed: float  # Preserve requested speaking speed

    volume: float  # Preserve requested speech volume

    audio_url: str  # Provide the generated audio retrieval endpoint

    audio: TTSAudioMetadata  # Include generated audio properties

    metrics: TTSMetrics  # Include speech synthesis performance measurements
