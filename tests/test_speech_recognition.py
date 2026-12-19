
from types import SimpleNamespace  # Import synthetic inference objects
from unittest.mock import patch  # Import dependency mocking

import pytest  # Import automated testing support

from fastapi.testclient import TestClient  # Import FastAPI integration testing

from backend.app.main import app  # Import the FastAPI application
from backend.app.schemas.speech import AudioMetadata  # Import audio metadata validation

from backend.app.services.audio_service import (
    AudioService,
    AudioValidationError,
)  # Import audio preprocessing validation

from backend.app.services.whisper_service import (
    WhisperService,
    WhisperServiceError,
)  # Import the reusable speech recognition service


client = TestClient(app)  # Initialize the API integration test client


@pytest.fixture
def metadata():

    return AudioMetadata(
        filename="sample.wav",
        original_size_bytes=1000,
        original_duration_seconds=5.0,
        sample_rate=16000,
        channels=1,
        processed_duration_seconds=5.0,
    )  # Construct synthetic standardized audio metadata


@pytest.fixture
def fake_model():

    word = SimpleNamespace(
        start=0.0,
        end=0.5,
        word="Hello",
        probability=0.98,
    )  # Construct a synthetic recognized word

    segment = SimpleNamespace(
        id=0,
        start=0.0,
        end=1.0,
        text="Hello",
        avg_logprob=-0.1,
        no_speech_prob=0.01,
        words=[word],
    )  # Construct a synthetic transcription segment

    info = SimpleNamespace(
        language="en",
        language_probability=0.99,
    )  # Construct synthetic language detection information

    model = SimpleNamespace(
        transcribe=lambda *args, **kwargs: (
            iter([segment]),
            info,
        )
    )  # Construct a mock Whisper model

    return model  # Return the synthetic speech recognition model


@pytest.mark.parametrize(
    "filename",
    ["sample.wav", "sample.mp3", "sample.webm", "sample.flac"],
)
def test_supported_audio_formats(filename):

    AudioService().validate_upload(
        filename,
        1000,
    )  # Verify supported audio file extensions


def test_unsupported_audio_format():

    with pytest.raises(AudioValidationError):

        AudioService().validate_upload(
            "sample.exe",
            1000,
        )  # Reject unsupported file formats


def test_empty_audio():

    with pytest.raises(AudioValidationError):

        AudioService().validate_upload(
            "sample.wav",
            0,
        )  # Reject empty audio files


def test_oversized_audio():

    with pytest.raises(AudioValidationError):

        AudioService().validate_upload(
            "sample.wav",
            100 * 1024 * 1024,
        )  # Reject oversized audio files


def test_model_initial_status():

    service = WhisperService()  # Initialize an unloaded speech service

    assert service.get_status()["loaded"] is False  # Verify lazy model initialization


def test_transcription(metadata, fake_model):

    service = WhisperService()  # Initialize the speech service

    with patch(
        "backend.app.services.whisper_service.WhisperModel",
        return_value=fake_model,
    ):

        result = service.transcribe(
            "sample.wav",
            metadata,
        )  # Execute synthetic speech recognition

    assert result.transcript == "Hello"  # Verify recognized text
    assert result.language == "en"  # Verify language detection
    assert result.speech_detected is True  # Verify speech detection
    assert result.metrics.segment_count == 1  # Verify segment accounting
    assert result.metrics.word_count == 1  # Verify word accounting


def test_model_reuse(metadata, fake_model):

    service = WhisperService()  # Initialize the speech service

    with patch(
        "backend.app.services.whisper_service.WhisperModel",
        return_value=fake_model,
    ) as constructor:

        first = service.transcribe(
            "sample.wav",
            metadata,
        )  # Execute the first transcription

        second = service.transcribe(
            "sample.wav",
            metadata,
        )  # Execute a subsequent transcription

    assert constructor.call_count == 1  # Verify model reuse

    assert first.metrics.model_loaded_for_request is True  # Verify first-request loading

    assert second.metrics.model_loaded_for_request is False  # Verify subsequent model reuse

    assert second.metrics.model_load_seconds == 0  # Verify no repeated initialization


def test_word_timestamps(metadata, fake_model):

    service = WhisperService()  # Initialize the speech service

    with patch(
        "backend.app.services.whisper_service.WhisperModel",
        return_value=fake_model,
    ):

        result = service.transcribe(
            "sample.wav",
            metadata,
        )  # Execute timestamped transcription

    word = result.segments[0].words[0]  # Retrieve the recognized word

    assert word.word == "Hello"  # Verify word preservation
    assert word.start == 0.0  # Verify starting timestamp
    assert word.end == 0.5  # Verify ending timestamp
    assert word.probability == 0.98  # Verify probability preservation


def test_model_loading_failure(metadata):

    service = WhisperService()  # Initialize the speech service

    with patch(
        "backend.app.services.whisper_service.WhisperModel",
        side_effect=RuntimeError("Model unavailable"),
    ):

        with pytest.raises(WhisperServiceError):

            service.transcribe(
                "sample.wav",
                metadata,
            )  # Verify model initialization error handling


def test_no_speech(metadata):

    service = WhisperService()  # Initialize the speech service

    fake = SimpleNamespace(
        transcribe=lambda *args, **kwargs: (
            iter([]),
            SimpleNamespace(
                language="en",
                language_probability=0.5,
            ),
        )
    )  # Construct an empty speech recognition result

    with patch(
        "backend.app.services.whisper_service.WhisperModel",
        return_value=fake,
    ):

        result = service.transcribe(
            "sample.wav",
            metadata,
        )  # Process a synthetic silent audio result

    assert result.transcript == ""  # Verify empty transcription preservation

    assert result.speech_detected is False  # Verify no-speech detection


def test_speech_models_endpoint():

    response = client.get(
        "/api/v1/speech/models"
    )  # Request speech model configuration

    assert response.status_code == 200  # Verify endpoint availability

    assert "base" in response.json()["supported_model_sizes"]  # Verify supported model information


def test_speech_status_endpoint():

    response = client.get(
        "/api/v1/speech/status"
    )  # Request speech model status

    assert response.status_code == 200  # Verify endpoint availability

    assert "loaded" in response.json()  # Verify model loading information


def test_missing_audio_upload():

    response = client.post(
        "/api/v1/speech/transcribe"
    )  # Submit a request without audio

    assert response.status_code == 422  # Verify required upload validation


def test_invalid_audio_extension():

    response = client.post(
        "/api/v1/speech/transcribe",
        files={
            "file": (
                "sample.exe",
                b"invalid",
                "application/octet-stream",
            )
        },
    )  # Submit an unsupported audio file

    assert response.status_code == 415  # Verify unsupported format rejection


def test_empty_audio_upload():

    response = client.post(
        "/api/v1/speech/transcribe",
        files={
            "file": (
                "sample.wav",
                b"",
                "audio/wav",
            )
        },
    )  # Submit an empty audio file

    assert response.status_code == 422  # Verify empty upload rejection


def test_invalid_language():

    response = client.post(
        "/api/v1/speech/transcribe",
        files={
            "file": (
                "sample.wav",
                b"audio",
                "audio/wav",
            )
        },
        data={"language": "invalid-language"},
    )  # Submit a malformed language code

    assert response.status_code == 422  # Verify language validation


def test_successful_transcription_api(metadata, fake_model):

    service = WhisperService()  # Initialize an isolated speech service

    with patch(
        "backend.app.services.whisper_service.WhisperModel",
        return_value=fake_model,
    ), patch(
        "backend.app.api.speech_routes.audio_service.preprocess",
        return_value=metadata,
    ), patch(
        "backend.app.api.speech_routes.whisper_service",
        service,
    ):

        response = client.post(
            "/api/v1/speech/transcribe",
            files={
                "file": (
                    "sample.wav",
                    b"synthetic-audio",
                    "audio/wav",
                )
            },
        )  # Execute a mocked end-to-end transcription request

    assert response.status_code == 200  # Verify successful API processing

    assert response.json()["transcript"] == "Hello"  # Verify transcription response

    assert response.json()["speech_detected"] is True  # Verify speech detection response
