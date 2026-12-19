
from pydantic import BaseModel, Field  # Import structured data validation


class SpeechWord(BaseModel):

    start: float = Field(ge=0)  # Word starting timestamp in seconds
    end: float = Field(ge=0)  # Word ending timestamp in seconds
    word: str  # Recognized word
    probability: float = Field(ge=0, le=1)  # Model-reported word probability


class SpeechSegment(BaseModel):

    segment_id: int  # Unique segment identifier within the transcription
    start: float = Field(ge=0)  # Segment starting timestamp
    end: float = Field(ge=0)  # Segment ending timestamp
    text: str  # Recognized segment text

    average_log_probability: float  # Average model log probability
    no_speech_probability: float = Field(ge=0, le=1)  # Estimated no-speech probability

    words: list[SpeechWord] = Field(
        default_factory=list
    )  # Store individual word timestamps


class AudioMetadata(BaseModel):

    filename: str  # Original uploaded filename
    original_size_bytes: int = Field(gt=0)  # Original audio file size
    original_duration_seconds: float = Field(gt=0)  # Original audio duration

    sample_rate: int = Field(gt=0)  # Processed audio sample rate
    channels: int = Field(gt=0)  # Processed audio channel count
    processed_duration_seconds: float = Field(gt=0)  # Processed audio duration


class SpeechMetrics(BaseModel):

    preprocessing_seconds: float = Field(ge=0)  # Audio preprocessing duration
    model_load_seconds: float = Field(ge=0)  # Model initialization duration
    transcription_seconds: float = Field(ge=0)  # Actual transcription duration
    total_processing_seconds: float = Field(ge=0)  # Complete service processing duration

    real_time_factor: float = Field(ge=0)  # Transcription time divided by audio duration
    processing_speed: float = Field(gt=0)  # Audio duration divided by transcription time

    segment_count: int = Field(ge=0)  # Number of recognized segments
    word_count: int = Field(ge=0)  # Number of recognized whitespace-delimited words

    model_loaded_for_request: bool  # Identify whether this request initialized the model


class SpeechResponse(BaseModel):

    success: bool = True  # Indicate successful speech processing
    speech_detected: bool  # Indicate whether nonempty speech was recognized

    model: str  # Whisper model used
    device: str  # Inference device used
    compute_type: str  # Inference precision used

    language: str  # Detected or requested language
    language_probability: float = Field(ge=0, le=1)  # Model-reported language probability
    language_detection_automatic: bool  # Identify automatic language detection
    language_probabilities: dict[str, float] | None = None  # Top candidate languages reported by Whisper

    transcript: str  # Complete recognized text

    audio: AudioMetadata  # Original and processed audio information
    metrics: SpeechMetrics  # Speech recognition performance measurements

    segments: list[SpeechSegment] = Field(
        default_factory=list
    )  # Store timestamped transcription segments
