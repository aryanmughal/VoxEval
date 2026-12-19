
import wave  # Import WAV audio processing

from unittest.mock import MagicMock, patch  # Import model simulation tools
from uuid import uuid4  # Import unique test identifiers

import numpy as np  # Import numerical audio generation
import pytest  # Import the automated testing framework

from fastapi.testclient import TestClient  # Import REST API testing tools
from pydantic import ValidationError  # Import schema validation errors

from backend.app.main import app  # Import the FastAPI application

from backend.app.schemas.tts import TTSRequest  # Import synthesis request validation

from backend.app.services.piper_service import (
    PiperService,
    PiperServiceError,
    TTSValidationError,
)  # Import the TTS service and exceptions


client = TestClient(app)  # Create the REST API test client


def write_fake_speech(text, wav_file, syn_config=None):

    samples = np.full(
        22050,
        1000,
        dtype="<i2",
    )  # Create one second of nonzero PCM test samples

    wav_file.setnchannels(1)  # Configure mono audio

    wav_file.setsampwidth(2)  # Configure PCM16 audio

    wav_file.setframerate(22050)  # Configure audio sampling frequency

    wav_file.writeframes(
        samples.tobytes()
    )  # Write simulated audio samples


@pytest.fixture
def service(tmp_path):

    model_directory = (
        tmp_path / "models"
    )  # Create an isolated test model directory

    model_directory.mkdir()  # Initialize the test model directory

    instance = PiperService(
        model_directory=model_directory,
        output_directory=tmp_path / "audio",
    )  # Create an isolated TTS service

    instance.model_path.touch()  # Simulate the downloaded model file

    instance.config_path.touch()  # Simulate the model configuration file

    return instance  # Return the isolated service


@pytest.mark.parametrize("text", ["", " ", "\n"])
def test_blank_text_rejected(text):

    with pytest.raises(ValidationError):

        TTSRequest(text=text)  # Verify blank synthesis text is rejected


@pytest.mark.parametrize("speed", [0.4, 2.1])
def test_invalid_speed_rejected(speed):

    with pytest.raises(ValidationError):

        TTSRequest(
            text="Hello",
            speed=speed,
        )  # Verify unsupported speaking speeds are rejected


@pytest.mark.parametrize("volume", [0.0, 1.1])
def test_invalid_volume_rejected(volume):

    with pytest.raises(ValidationError):

        TTSRequest(
            text="Hello",
            volume=volume,
        )  # Verify unsupported volume values are rejected


def test_excessive_text_rejected():

    with pytest.raises(ValidationError):

        TTSRequest(
            text="a" * 2001
        )  # Verify the maximum text length


def test_default_request_values():

    request = TTSRequest(
        text="Hello VoxEval AI"
    )  # Create a valid synthesis request

    assert request.speed == 1.0  # Verify default speaking speed

    assert request.volume == 1.0  # Verify default speech volume


def test_initial_model_status(service):

    status = service.get_status()  # Retrieve the initial model status

    assert status["loaded"] is False  # Verify lazy model initialization

    assert status["model_exists"] is True  # Verify model file availability

    assert status["config_exists"] is True  # Verify configuration availability


def test_missing_model(service):

    service.model_path.unlink()  # Simulate a missing voice model

    with pytest.raises(PiperServiceError):

        service.synthesize(
            TTSRequest(text="Hello")
        )  # Verify missing model handling


def test_unsupported_voice(service):

    with pytest.raises(TTSValidationError):

        service.synthesize(
            TTSRequest(
                text="Hello",
                voice="unsupported-voice",
            )
        )  # Verify unsupported voice handling


def test_successful_synthesis(service):

    fake_voice = MagicMock()  # Create a simulated Piper voice

    fake_voice.synthesize_wav.side_effect = (
        write_fake_speech
    )  # Configure simulated WAV generation

    with patch(
        "backend.app.services.piper_service.PiperVoice.load",
        return_value=fake_voice,
    ):

        result = service.synthesize(
            TTSRequest(text="Hello VoxEval AI")
        )  # Execute simulated speech synthesis

    assert result.success is True  # Verify successful synthesis

    assert result.audio.sample_rate == 22050  # Verify audio sampling frequency

    assert result.audio.channels == 1  # Verify mono audio

    assert result.audio.duration_seconds == 1.0  # Verify audio duration

    assert result.metrics.model_loaded_for_request is True  # Verify first-request initialization

    assert service.get_audio_path(
        result.audio_id
    ).is_file()  # Verify generated audio exists


def test_model_reuse(service):

    fake_voice = MagicMock()  # Create a simulated voice model

    fake_voice.synthesize_wav.side_effect = (
        write_fake_speech
    )  # Configure simulated audio generation

    with patch(
        "backend.app.services.piper_service.PiperVoice.load",
        return_value=fake_voice,
    ) as loader:

        first = service.synthesize(
            TTSRequest(text="First request")
        )  # Execute the first synthesis request

        second = service.synthesize(
            TTSRequest(text="Second request")
        )  # Execute the second synthesis request

    assert loader.call_count == 1  # Verify the model was initialized only once

    assert first.metrics.model_loaded_for_request is True  # Verify first-request initialization

    assert second.metrics.model_loaded_for_request is False  # Verify second-request model reuse

    assert second.metrics.model_load_seconds == 0.0  # Verify zero additional initialization latency

    assert first.audio_id != second.audio_id  # Verify unique audio identifiers


def test_synthesis_parameters(service):

    fake_voice = MagicMock()  # Create a simulated voice model

    fake_voice.synthesize_wav.side_effect = (
        write_fake_speech
    )  # Configure simulated audio generation

    with patch(
        "backend.app.services.piper_service.PiperVoice.load",
        return_value=fake_voice,
    ):

        service.synthesize(
            TTSRequest(
                text="Test speech",
                speed=1.5,
                volume=0.5,
            )
        )  # Execute synthesis with custom parameters

    config = fake_voice.synthesize_wav.call_args.kwargs[
        "syn_config"
    ]  # Retrieve the supplied Piper synthesis configuration

    assert config.length_scale == pytest.approx(
        1 / 1.5
    )  # Verify speaking speed conversion

    assert config.volume == 0.5  # Verify volume configuration


def test_failed_synthesis_cleanup(service):

    fake_voice = MagicMock()  # Create a simulated voice model

    fake_voice.synthesize_wav.side_effect = RuntimeError(
        "Simulated inference failure"
    )  # Simulate speech generation failure

    with patch(
        "backend.app.services.piper_service.PiperVoice.load",
        return_value=fake_voice,
    ):

        with pytest.raises(PiperServiceError):

            service.synthesize(
                TTSRequest(text="Hello")
            )  # Verify inference failure handling

    assert not list(
        service.output_directory.iterdir()
    )  # Verify incomplete audio files were removed


def test_missing_audio(service):

    with pytest.raises(FileNotFoundError):

        service.get_audio_path(
            uuid4()
        )  # Verify missing audio retrieval handling


def test_silent_audio_rejected(tmp_path):

    path = tmp_path / "silent.wav"  # Define a silent audio file

    with wave.open(str(path), "wb") as audio:

        audio.setnchannels(1)  # Configure mono audio

        audio.setsampwidth(2)  # Configure PCM16 audio

        audio.setframerate(22050)  # Configure audio sampling frequency

        audio.writeframes(
            b"\x00\x00" * 22050
        )  # Generate one second of silence

    with pytest.raises(PiperServiceError):

        PiperService.inspect_audio(
            path
        )  # Verify silent output is rejected


def test_models_endpoint():

    response = client.get(
        "/api/v1/tts/models"
    )  # Request configured voice models

    assert response.status_code == 200  # Verify successful API response

    assert response.json()["engine"] == "piper"  # Verify synthesis engine identity


def test_status_endpoint():

    response = client.get(
        "/api/v1/tts/status"
    )  # Request model initialization status

    assert response.status_code == 200  # Verify successful API response

    assert "loaded" in response.json()  # Verify loading status is included


def test_invalid_request_endpoint():

    response = client.post(
        "/api/v1/tts/synthesize",
        json={"text": " "},
    )  # Submit invalid synthesis text

    assert response.status_code == 422  # Verify request validation


def test_invalid_audio_id_endpoint():

    response = client.get(
        "/api/v1/tts/audio/invalid-id"
    )  # Request an invalid audio identifier

    assert response.status_code == 422  # Verify UUID validation


def test_missing_audio_endpoint():

    response = client.get(
        f"/api/v1/tts/audio/{uuid4()}"
    )  # Request a nonexistent audio file

    assert response.status_code == 404  # Verify missing audio handling


def test_synthesis_and_playback_endpoints(service):

    fake_voice = MagicMock()  # Create a simulated voice model

    fake_voice.synthesize_wav.side_effect = (
        write_fake_speech
    )  # Configure simulated audio generation

    with patch(
        "backend.app.api.tts_routes.piper_service",
        service,
    ), patch(
        "backend.app.services.piper_service.PiperVoice.load",
        return_value=fake_voice,
    ):

        response = client.post(
            "/api/v1/tts/synthesize",
            json={"text": "Hello VoxEval AI"},
        )  # Execute simulated synthesis through the REST API

        assert response.status_code == 201  # Verify successful audio creation

        result = response.json()  # Retrieve generated audio metadata

        playback = client.get(
            result["audio_url"]
        )  # Retrieve the generated speech file

    assert playback.status_code == 200  # Verify successful audio retrieval

    assert playback.headers["content-type"].startswith(
        "audio/wav"
    )  # Verify the audio media type

    assert playback.content.startswith(
        b"RIFF"
    )  # Verify the WAV container signature
