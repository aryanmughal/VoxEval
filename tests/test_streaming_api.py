
import json  # Import JSON decoding utilities

from types import SimpleNamespace  # Import lightweight simulated service containers

import pytest  # Import the automated testing framework

from fastapi import FastAPI  # Import the test application framework

from fastapi.testclient import TestClient  # Import the HTTP API testing client

from backend.app.api import streaming_routes  # Import the streaming router module

from backend.app.schemas.streaming import StreamChunkEvent, StreamCompletionEvent  # Import simulated streaming event schemas

from backend.app.services.ollama_stream_service import OllamaStreamError  # Import the streaming inference exception

from backend.app.utils.sse import encode_sse  # Import the SSE encoding utility


async def fake_stream(**kwargs):  # Define a successful deterministic inference stream

    yield StreamChunkEvent(content="Hello", chunk_index=1, elapsed_seconds=1.0)  # Generate the first text fragment

    yield StreamChunkEvent(content=" VoxEval AI", chunk_index=2, elapsed_seconds=1.2)  # Generate the second text fragment

    yield StreamCompletionEvent(  # Generate a successful completion event
        model="qwen2.5:3b",
        response="Hello VoxEval AI",
        chunk_count=2,
        ttft_approximation_seconds=1.0,
        total_latency_seconds=2.0,
        completion_reason="stop",
        raw_metrics={
            "total_duration": 1_800_000_000,
            "eval_count": 10,
            "eval_duration": 1_000_000_000,
        },
    )


async def fake_failure(**kwargs):  # Define a failing inference stream

    yield StreamChunkEvent(content="Partial", chunk_index=1, elapsed_seconds=1.0)  # Generate incomplete text

    raise OllamaStreamError("Simulated inference failure.")  # Simulate an upstream streaming error


async def fake_incomplete(**kwargs):  # Define an incomplete inference stream

    yield StreamChunkEvent(content="Partial", chunk_index=1, elapsed_seconds=1.0)  # End without a completion event


def parse_events(response):  # Decode the SSE response into structured events

    events = []  # Initialize the parsed event collection

    for frame in response.text.strip().split("\n\n"):  # Separate complete SSE messages

        if not frame:  # Ignore empty messages
            continue  # Proceed to the next message

        lines = frame.splitlines()  # Separate the SSE message lines

        event_name = lines[0].removeprefix("event: ")  # Extract the event name

        data = json.loads(lines[1].removeprefix("data: "))  # Decode the JSON event data

        assert data["event"] == event_name  # Verify event-name consistency

        events.append(data)  # Preserve the decoded event

    return events  # Return the structured event collection


@pytest.fixture  # Create an isolated HTTP test application
def client(monkeypatch):

    monkeypatch.setattr(streaming_routes, "ollama_stream_service", SimpleNamespace(stream_chat=fake_stream))  # Replace live inference with deterministic test data

    app = FastAPI()  # Create the isolated test application

    app.include_router(streaming_routes.router)  # Register the streaming router

    with TestClient(app) as test_client:  # Manage the HTTP testing client

        yield test_client  # Supply the client to each automated test


def test_sse_encoding():

    result = encode_sse("chunk", {"event": "chunk", "content": "Hello"})  # Encode a structured SSE event

    assert result.startswith("event: chunk\n")  # Verify the event name format

    assert result.endswith("\n\n")  # Verify the SSE message delimiter


def test_sse_unicode():

    result = encode_sse("chunk", {"event": "chunk", "content": "नमस्ते"})  # Encode multilingual text

    assert "नमस्ते" in result  # Verify Unicode preservation


def test_sse_invalid_event_name():

    with pytest.raises(ValueError):  # Expect malformed event-name rejection

        encode_sse("chunk\ninvalid", {})  # Submit an invalid event name


def test_stateless_stream_status(client):

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello"})  # Execute a stateless streaming request

    assert response.status_code == 200  # Verify successful HTTP status


def test_stream_content_type(client):

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello"})  # Execute the streaming request

    assert response.headers["content-type"].startswith("text/event-stream")  # Verify SSE response format


def test_stream_event_sequence(client):

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello"})  # Execute successful streaming

    events = parse_events(response)  # Decode the returned SSE events

    assert [event["event"] for event in events] == ["start", "chunk", "chunk", "done"]  # Verify the complete event sequence


def test_stream_response_reconstruction(client):

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello"})  # Execute the streaming request

    events = parse_events(response)  # Decode the generated events

    text = "".join(event["content"] for event in events if event["event"] == "chunk")  # Reconstruct the response

    assert text == events[-1]["response"]  # Verify complete response reconstruction


def test_stream_research_metrics(client):

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello"})  # Execute the streaming experiment

    completion = parse_events(response)[-1]  # Retrieve the completion event

    assert completion["metrics"]["tokens_per_second"] == pytest.approx(10.0)  # Verify generation throughput

    assert completion["metrics"]["ttft_approximation_seconds"] == pytest.approx(1.0)  # Verify first-text latency

    assert completion["persisted"] is False  # Verify stateless operation


def test_stream_blank_prompt(client):

    response = client.post("/api/v1/chat/stream", json={"prompt": "   "})  # Submit a whitespace-only prompt

    assert response.status_code == 422  # Verify input validation


def test_stream_invalid_temperature(client):

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello", "temperature": 3.0})  # Submit an invalid temperature

    assert response.status_code == 422  # Verify parameter validation


def test_stream_inference_failure(client, monkeypatch):

    monkeypatch.setattr(streaming_routes, "ollama_stream_service", SimpleNamespace(stream_chat=fake_failure))  # Simulate an upstream inference failure

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello"})  # Execute the failing streaming request

    events = parse_events(response)  # Decode the returned events

    assert response.status_code == 200  # Verify that HTTP headers were already transmitted

    assert events[-1]["event"] == "error"  # Verify the terminal error event

    assert events[-1]["code"] == "inference_failed"  # Verify the structured error code

    assert not any(event["event"] == "done" for event in events)  # Verify that failure does not produce successful completion


def test_stream_incomplete_response(client, monkeypatch):

    monkeypatch.setattr(streaming_routes, "ollama_stream_service", SimpleNamespace(stream_chat=fake_incomplete))  # Simulate incomplete inference

    response = client.post("/api/v1/chat/stream", json={"prompt": "Hello"})  # Execute the incomplete streaming request

    events = parse_events(response)  # Decode the returned events

    assert events[-1]["event"] == "error"  # Verify incomplete stream rejection


def test_persistent_stream_missing_conversation(client, monkeypatch):

    repository = SimpleNamespace(get_conversation=lambda conversation_id: None)  # Simulate a missing conversation

    monkeypatch.setattr(streaming_routes, "conversation_repository", repository)  # Replace the live repository

    response = client.post("/api/v1/conversations/missing-id/messages/stream", json={"prompt": "Hello"})  # Request a missing conversation

    assert response.status_code == 404  # Verify rejection before streaming begins


def test_persistent_stream_success(client, monkeypatch, tmp_path):

    from unittest.mock import AsyncMock  # Import simulated non-streaming inference support

    from backend.app.db.database import initialize_database  # Import database initialization

    from backend.app.repositories.conversation_repository import ConversationRepository  # Import the actual repository

    from backend.app.schemas.conversation import ConversationCreate  # Import conversation creation schema

    from backend.app.services.conversation_service import ConversationService  # Import the existing context builder

    from backend.app.services.conversation_stream_service import ConversationStreamService  # Import the actual persistent streaming service

    from backend.app.services.streaming_metrics_service import StreamingMetricsService  # Import the actual research metrics processor

    db_path = tmp_path / "streaming_api_test.db"  # Define an isolated test database

    initialize_database(db_path)  # Initialize the database tables

    repository = ConversationRepository(db_path)  # Create the isolated repository

    context_service = ConversationService(repository, AsyncMock())  # Create the existing context builder

    service = ConversationStreamService(  # Create the actual persistent streaming service
        repository=repository,
        context_service=context_service,
        stream_service=SimpleNamespace(stream_chat=fake_stream),
        metrics_service=StreamingMetricsService(),
    )

    monkeypatch.setattr(streaming_routes, "conversation_repository", repository)  # Inject the isolated repository

    monkeypatch.setattr(streaming_routes, "conversation_stream_service", service)  # Inject the isolated streaming service

    conversation = repository.create_conversation(ConversationCreate(title="Streaming API Test"))  # Create an isolated conversation

    conversation_id = conversation["id"]  # Preserve the test conversation identifier

    response = client.post(f"/api/v1/conversations/{conversation_id}/messages/stream", json={"prompt": "Hello"})  # Execute persistent streaming

    events = parse_events(response)  # Decode the returned events

    assert response.status_code == 200  # Verify successful HTTP status

    assert events[-1]["event"] == "done"  # Verify successful completion

    assert events[-1]["persisted"] is True  # Verify successful persistence

    history = repository.get_messages(conversation_id)  # Retrieve stored messages

    assert len(history) == 2  # Verify atomic storage of the conversation turn

    assert history[1]["id"] == events[-1]["assistant_message_id"]  # Verify the persisted assistant identifier
