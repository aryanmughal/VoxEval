
from types import SimpleNamespace  # Import lightweight test objects

from unittest.mock import AsyncMock, MagicMock, patch  # Import service simulation tools

from uuid import uuid4  # Import unique test identifiers

import pytest  # Import the automated testing framework

from fastapi.testclient import TestClient  # Import REST API testing tools

from backend.app.main import app  # Import the existing FastAPI application

from backend.app.services.spoken_voice_service import (
    SpokenVoiceService,
)  # Import the unified voice service

from backend.app.services.piper_service import (
    PiperServiceError,
)  # Import speech synthesis failures

from backend.app.services.voice_service import (
    NoSpeechDetectedError,
)  # Import speech recognition failures
from backend.app.schemas.voice import VoiceResponse  # Import the validated conversational response

from backend.app.schemas.tts import TTSResponse  # Import the validated synthesis response

from backend.app.services.piper_service import TTSValidationError  # Import synthesis validation failures

client = TestClient(app)  # Create the REST API test client

@pytest.fixture
def anyio_backend():

    return "asyncio"  # Execute asynchronous tests using Python's asyncio backend
@pytest.fixture
def mock_speech():

    return SimpleNamespace(
        transcript="What is artificial intelligence?",
        speech_detected=True,
        metrics=SimpleNamespace(
            total_processing_seconds=1.5,
            real_time_factor=0.3,
        ),
    )  # Create simulated speech recognition results
@pytest.mark.anyio  # Use the already installed AnyIO testing plugin
async def test_no_speech_stops_pipeline(mock_speech):

    mock_voice = AsyncMock()  # Simulate the existing voice service

    mock_voice.respond.side_effect = NoSpeechDetectedError(
        "No speech detected."
    )  # Simulate recognition failure

    mock_tts = MagicMock()  # Simulate the Piper service

    service = SpokenVoiceService(
        conversation_voice_service=mock_voice,
        synthesis_service=mock_tts,
    )  # Create an isolated spoken voice service

    with pytest.raises(NoSpeechDetectedError):

        await service.respond(
            conversation_id=str(uuid4()),
            speech=mock_speech,
        )  # Verify that recognition failure is preserved

    mock_tts.synthesize.assert_not_called()  # Verify synthesis was not attempted
@pytest.mark.anyio  # Use the already installed AnyIO testing plugin
async def test_llm_failure_stops_synthesis(mock_speech):

    mock_voice = AsyncMock()  # Simulate the conversational voice service

    mock_voice.respond.side_effect = RuntimeError(
        "Simulated inference failure"
    )  # Simulate an LLM processing failure

    mock_tts = MagicMock()  # Simulate the speech synthesis service

    service = SpokenVoiceService(
        conversation_voice_service=mock_voice,
        synthesis_service=mock_tts,
    )  # Create an isolated spoken conversation service

    with pytest.raises(RuntimeError):

        await service.respond(
            conversation_id=str(uuid4()),
            speech=mock_speech,
        )  # Verify inference failure is propagated

    mock_tts.synthesize.assert_not_called()  # Verify failed inference does not trigger synthesis

def test_spoken_endpoint_missing_upload():

    response = client.post(
        f"/api/v1/voice/conversations/{uuid4()}/spoken-messages"
    )  # Submit a request without an audio file

    assert response.status_code == 422  # Verify required audio validation

def test_spoken_endpoint_missing_conversation():

    with patch(
        "backend.app.api.voice_routes.conversation_repository.get_conversation",
        return_value=None,
    ):

        response = client.post(
            f"/api/v1/voice/conversations/{uuid4()}/spoken-messages",
            files={
                "file": ("sample.wav", b"test", "audio/wav")
            },
        )  # Submit audio to a nonexistent conversation

    assert response.status_code == 404  # Verify conversation validation

@pytest.mark.parametrize("speed", [0.4, 2.1])
def test_spoken_endpoint_invalid_speed(speed):

    response = client.post(
        f"/api/v1/voice/conversations/{uuid4()}/spoken-messages",
        files={
            "file": ("sample.wav", b"test", "audio/wav")
        },
        data={"speed": str(speed)},
    )  # Submit an unsupported speaking speed

    assert response.status_code == 422  # Verify speed validation

@pytest.mark.parametrize("volume", [0.0, 1.1])
def test_spoken_endpoint_invalid_volume(volume):

    response = client.post(
        f"/api/v1/voice/conversations/{uuid4()}/spoken-messages",
        files={
            "file": ("sample.wav", b"test", "audio/wav")
        },
        data={"volume": str(volume)},
    )  # Submit an unsupported speech volume

    assert response.status_code == 422  # Verify volume validation

@pytest.fixture
def valid_voice_response():

    conversation_id = str(uuid4())  # Generate an isolated conversation identifier

    return VoiceResponse(
        conversation_id=conversation_id,
        speech={
            "success": True,
            "speech_detected": True,
            "model": "base",
            "device": "cpu",
            "compute_type": "int8",
            "language": "en",
            "language_probability": 0.99,
            "language_detection_automatic": False,
            "transcript": "What is machine learning?",
            "audio": {
                "filename": "question.wav",
                "original_size_bytes": 160044,
                "original_duration_seconds": 5.0,
                "sample_rate": 16000,
                "channels": 1,
                "processed_duration_seconds": 5.0,
            },
            "metrics": {
                "preprocessing_seconds": 0.1,
                "model_load_seconds": 0.0,
                "transcription_seconds": 1.4,
                "total_processing_seconds": 1.5,
                "real_time_factor": 0.28,
                "processing_speed": 5.0 / 1.4,
                "segment_count": 1,
                "word_count": 4,
                "model_loaded_for_request": False,
            },
            "segments": [
                {
                    "segment_id": 1,
                    "start": 0.0,
                    "end": 4.0,
                    "text": "What is machine learning?",
                    "average_log_probability": -0.1,
                    "no_speech_probability": 0.01,
                    "words": [],
                }
            ],
        },
        conversation={
            "conversation_id": conversation_id,
            "model": "qwen2.5:3b",
            "prompt": "What is machine learning?",
            "response": "Machine learning enables computers to learn from data.",
            "context_messages": 2,
            "user_message_id": str(uuid4()),
            "assistant_message_id": str(uuid4()),
            "metrics": {
                "response_time_seconds": 2.0,
                "generation_time_seconds": 1.5,
                "model_load_time_seconds": 0.0,
                "prompt_tokens": 20,
                "generated_tokens": 12,
                "tokens_per_second": 8.0,
                "total_duration_seconds": 1.9,
            },
            "success": True,
        },
        metrics={
            "speech_processing_seconds": 1.5,
            "llm_processing_seconds": 2.0,
            "total_processing_seconds": 3.5,
        },
    )  # Construct a complete validated ASR-LLM response


@pytest.fixture
def valid_tts_response(valid_voice_response):

    audio_id = uuid4()  # Generate a unique test audio identifier

    return TTSResponse(
        audio_id=audio_id,
        voice="en_US-lessac-medium",
        text=valid_voice_response.conversation.response,
        speed=1.0,
        volume=1.0,
        audio_url=f"/api/v1/tts/audio/{audio_id}",
        audio={
            "filename": f"{audio_id}.wav",
            "sample_rate": 22050,
            "channels": 1,
            "sample_width_bytes": 2,
            "frame_count": 44100,
            "duration_seconds": 2.0,
            "file_size_bytes": 88244,
            "peak_amplitude": 0.9,
            "rms_amplitude": 0.15,
            "sha256": "a" * 64,
        },
        metrics={
            "model_load_seconds": 0.0,
            "synthesis_seconds": 0.4,
            "total_processing_seconds": 0.5,
            "real_time_factor": 0.2,
            "processing_speed": 5.0,
            "input_characters": len(
                valid_voice_response.conversation.response
            ),
            "input_words": len(
                valid_voice_response.conversation.response.split()
            ),
            "model_loaded_for_request": False,
        },
    )  # Construct a complete validated simulated TTS response

@pytest.mark.anyio
async def test_successful_spoken_pipeline(
    valid_voice_response,
    valid_tts_response,
):

    mock_voice = AsyncMock()  # Simulate the existing conversational service

    mock_voice.respond.return_value = valid_voice_response  # Return a valid ASR-LLM result

    mock_tts = MagicMock()  # Simulate the speech synthesis service

    mock_tts.synthesize.return_value = valid_tts_response  # Return a valid synthesized response

    service = SpokenVoiceService(
        conversation_voice_service=mock_voice,
        synthesis_service=mock_tts,
    )  # Create an isolated spoken conversation service

    result = await service.respond(
        conversation_id=valid_voice_response.conversation_id,
        speech=valid_voice_response.speech,
    )  # Execute the simulated complete voice pipeline

    assert result.success is True  # Verify conversational success

    assert result.audio_available is True  # Verify synthesized audio availability

    assert result.tts_error is None  # Verify no synthesis error occurred

    assert result.tts == valid_tts_response  # Verify the generated audio response

    assert result.voice == valid_voice_response  # Verify the original conversation response

    mock_voice.respond.assert_awaited_once()  # Verify conversational processing occurred once

    mock_tts.synthesize.assert_called_once()  # Verify synthesis occurred once


@pytest.mark.anyio
async def test_llm_response_forwarded_to_tts(
    valid_voice_response,
    valid_tts_response,
):

    mock_voice = AsyncMock()  # Simulate conversational processing

    mock_voice.respond.return_value = valid_voice_response  # Supply the generated answer

    mock_tts = MagicMock()  # Simulate speech synthesis

    mock_tts.synthesize.return_value = valid_tts_response  # Supply generated audio

    service = SpokenVoiceService(
        conversation_voice_service=mock_voice,
        synthesis_service=mock_tts,
    )  # Create the isolated integration service

    await service.respond(
        conversation_id=valid_voice_response.conversation_id,
        speech=valid_voice_response.speech,
        speed=1.5,
        volume=0.5,
    )  # Execute the pipeline using custom synthesis parameters

    request = mock_tts.synthesize.call_args.args[0]  # Retrieve the forwarded synthesis request

    assert request.text == (
        valid_voice_response.conversation.response
    )  # Verify the LLM answer is forwarded to Piper

    assert request.speed == 1.5  # Verify speaking speed forwarding

    assert request.volume == 0.5  # Verify volume forwarding


@pytest.mark.anyio
async def test_unified_pipeline_metrics(
    valid_voice_response,
    valid_tts_response,
):

    mock_voice = AsyncMock()  # Simulate conversational processing

    mock_voice.respond.return_value = valid_voice_response  # Supply validated conversation metrics

    mock_tts = MagicMock()  # Simulate speech synthesis

    mock_tts.synthesize.return_value = valid_tts_response  # Supply validated synthesis metrics

    service = SpokenVoiceService(
        conversation_voice_service=mock_voice,
        synthesis_service=mock_tts,
    )  # Create the isolated integration service

    result = await service.respond(
        conversation_id=valid_voice_response.conversation_id,
        speech=valid_voice_response.speech,
    )  # Execute the simulated pipeline

    assert result.metrics.asr_seconds == 1.5  # Verify ASR latency forwarding

    assert result.metrics.llm_seconds == 2.0  # Verify LLM latency forwarding

    assert result.metrics.tts_seconds >= 0  # Verify measured synthesis stage latency

    assert result.metrics.end_to_end_seconds >= 1.5  # Verify combined measured processing latency

    assert result.metrics.asr_real_time_factor == 0.28  # Verify ASR efficiency

    assert result.metrics.tts_real_time_factor == 0.2  # Verify TTS efficiency

    assert result.metrics.llm_tokens_per_second == 8.0  # Verify LLM throughput

    assert result.metrics.response_audio_duration_seconds == 2.0  # Verify response audio duration

@pytest.mark.anyio
@pytest.mark.parametrize(
    "error_class",
    [PiperServiceError, TTSValidationError],
)
async def test_tts_failure_preserves_conversation(
    valid_voice_response,
    error_class,
):

    mock_voice = AsyncMock()  # Simulate successful conversational processing

    mock_voice.respond.return_value = valid_voice_response  # Supply the successful text response

    mock_tts = MagicMock()  # Simulate the speech synthesis service

    mock_tts.synthesize.side_effect = error_class(
        "Simulated TTS failure"
    )  # Simulate speech synthesis failure

    service = SpokenVoiceService(
        conversation_voice_service=mock_voice,
        synthesis_service=mock_tts,
    )  # Create an isolated spoken conversation service

    result = await service.respond(
        conversation_id=valid_voice_response.conversation_id,
        speech=valid_voice_response.speech,
    )  # Execute the pipeline with simulated TTS failure

    assert result.success is True  # Verify conversational success is preserved

    assert result.audio_available is False  # Verify unavailable audio is reported

    assert result.tts is None  # Verify no invalid audio response is returned

    assert result.tts_error is not None  # Verify synthesis failure information is returned

    assert result.voice == valid_voice_response  # Verify the successful text response is preserved

    assert result.metrics.tts_real_time_factor is None  # Verify unavailable synthesis metrics

    assert result.metrics.response_audio_duration_seconds is None  # Verify unavailable audio duration

    mock_voice.respond.assert_awaited_once()  # Verify the conversation was not processed twice

    mock_tts.synthesize.assert_called_once()  # Verify synthesis was attempted once
