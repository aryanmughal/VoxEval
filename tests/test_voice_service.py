
from types import SimpleNamespace  # Import synthetic speech results

from unittest.mock import AsyncMock, patch  # Import asynchronous dependency mocking

import asyncio  # Import asynchronous test execution

import pytest  # Import automated testing support

from fastapi.testclient import TestClient  # Import API integration testing

from backend.app.main import app  # Import the FastAPI application

from backend.app.services.voice_service import (
    VoiceService,
    NoSpeechDetectedError,
)  # Import voice conversation functionality


client = TestClient(app)  # Initialize the API test client


@pytest.mark.parametrize("transcript", ["", " ", "\n"])
def test_empty_transcript(transcript):

    llm = AsyncMock()  # Initialize a mocked conversational service

    service = VoiceService(llm)  # Initialize the isolated voice service

    speech = SimpleNamespace(
        transcript=transcript,
        speech_detected=True,
    )  # Construct an empty recognized speech result

    with pytest.raises(NoSpeechDetectedError):

        asyncio.run(
            service.respond("test-id", speech)
        )  # Verify empty transcript rejection

    llm.send_message.assert_not_awaited()  # Verify no unnecessary LLM inference


def test_no_speech_detected():

    llm = AsyncMock()  # Initialize a mocked conversational service

    service = VoiceService(llm)  # Initialize the isolated voice service

    speech = SimpleNamespace(
        transcript="",
        speech_detected=False,
    )  # Construct a silent audio result

    with pytest.raises(NoSpeechDetectedError):

        asyncio.run(
            service.respond("test-id", speech)
        )  # Verify silent audio rejection

    llm.send_message.assert_not_awaited()  # Verify no LLM request occurred


def test_transcript_forwarded_to_llm():

    llm = AsyncMock()  # Initialize a mocked conversational service

    llm.send_message.side_effect = LookupError(
        "Test conversation"
    )  # Stop execution after validating the forwarded request

    service = VoiceService(llm)  # Initialize the isolated voice service

    speech = SimpleNamespace(
        transcript="Explain artificial intelligence.",
        speech_detected=True,
    )  # Construct recognized speech

    with pytest.raises(LookupError):

        asyncio.run(
            service.respond(
                "test-id",
                speech,
                temperature=0.1,
                max_tokens=64,
            )
        )  # Execute the voice conversation request

    arguments = llm.send_message.await_args.args  # Retrieve the forwarded arguments

    assert arguments[0] == "test-id"  # Verify conversation identity

    assert arguments[1].prompt == speech.transcript  # Verify original transcript forwarding

    assert arguments[1].temperature == 0.1  # Verify temperature forwarding

    assert arguments[1].max_tokens == 64  # Verify token limit forwarding


def test_missing_voice_upload():

    response = client.post(
        "/api/v1/voice/conversations/test-id/messages"
    )  # Submit a voice request without an audio file

    assert response.status_code == 422  # Verify required audio validation


def test_missing_conversation():

    with patch(
        "backend.app.api.voice_routes.conversation_repository.get_conversation",
        return_value=None,
    ):

        response = client.post(
            "/api/v1/voice/conversations/missing-id/messages",
            files={
                "file": (
                    "sample.wav",
                    b"test",
                    "audio/wav",
                )
            },
        )  # Submit audio to an unknown conversation

    assert response.status_code == 404  # Verify missing conversation rejection


def test_invalid_temperature():

    response = client.post(
        "/api/v1/voice/conversations/test-id/messages",
        files={
            "file": (
                "sample.wav",
                b"test",
                "audio/wav",
            )
        },
        data={"temperature": "5"},
    )  # Submit an invalid inference temperature

    assert response.status_code == 422  # Verify inference parameter validation


def test_invalid_max_tokens():

    response = client.post(
        "/api/v1/voice/conversations/test-id/messages",
        files={
            "file": (
                "sample.wav",
                b"test",
                "audio/wav",
            )
        },
        data={"max_tokens": "0"},
    )  # Submit an invalid token limit

    assert response.status_code == 422  # Verify token limit validation
