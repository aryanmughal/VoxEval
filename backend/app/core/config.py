
from functools import lru_cache  # Import a decorator for caching configuration objects
from pathlib import Path  # Import tools for working with filesystem paths

from pydantic_settings import BaseSettings, SettingsConfigDict  # Import environment configuration utilities


PROJECT_ROOT = Path(__file__).resolve().parents[3]  # Locate the VoxEvalAI project root


class Settings(BaseSettings):  # Define the application's configuration structure

    app_name: str = "VoxEval AI"  # Store the application name

    app_version: str = "0.1.0"  # Store the application version

    app_env: str = "development"  # Define the application environment

    debug: bool = False  # Enable debugging during development

    ollama_base_url: str = "http://localhost:11434"  # Define the Ollama server address

    ollama_model: str = "qwen2.5:3b"  # Define the default language model

    ollama_timeout: float = 300.0  # Define the HTTP request timeout in seconds

    model_config = SettingsConfigDict(  # Configure how environment variables are loaded
        env_file=PROJECT_ROOT / ".env",  # Load configuration from the project root
        env_file_encoding="utf-8",  # Specify the configuration file encoding
        case_sensitive=False,  # Allow uppercase environment variable names
        extra="ignore",  # Ignore unrelated environment variables
    )

    whisper_model: str = "base"  # Select the multilingual Whisper model
    whisper_device: str = "cpu"  # Select the inference device
    whisper_compute_type: str = "int8"  # Configure optimized inference precision
    whisper_cpu_threads: int = 2  # Configure CPU inference threads
    whisper_num_workers: int = 1  # Configure model inference workers
    whisper_beam_size: int = 3  # Configure beam search size
    whisper_local_files_only: bool = True  # Use the locally downloaded model
    audio_max_upload_mb: int = 25  # Limit uploaded audio file size
    audio_max_duration_seconds: int = 300  # Limit audio duration to five minutes
    audio_sample_rate: int = 16000  # Configure standardized speech sampling rate
    audio_processing_timeout: int = 60  # Limit audio preprocessing duration

    translation_model: str | None = None  # Optional Ollama model for translation; defaults to ollama_model

        # ==================== PIPER TTS SETTINGS ====================

    tts_model: str = "en_US-lessac-medium"  # Select the default English voice

    tts_model_directory: str = "models/piper"  # Locate downloaded voice models

    tts_output_directory: str = "data/tts"  # Store generated speech files locally

    tts_max_text_length: int = 2000  # Limit text length for each synthesis request

    tts_default_speed: float = 1.0  # Configure normal speaking speed

    tts_default_volume: float = 1.0  # Configure normal speech volume

@lru_cache  # Cache the settings object to avoid repeatedly loading configuration
def get_settings() -> Settings:  # Define a function that returns application settings

    return Settings()  # Create and return the configuration object


settings = get_settings()  # Initialize the shared application configuration
