
import asyncio  # Import asynchronous execution and cancellation

import json  # Import JSON event decoding

from unittest.mock import AsyncMock  # Import simulated inference support

import pytest  # Import the automated testing framework

from fastapi import FastAPI  # Import the isolated test application

from fastapi.testclient import TestClient  # Import the HTTP testing client

from backend.app.api import streaming_routes  # Import the streaming REST router

from backend.app.core.streaming_policy import StreamingTimeoutPolicy  # Import configurable inference deadlines

from backend.app.core.streaming_exceptions import (
    FirstTextTimeoutError,
    StreamIdleTimeoutError,
    StreamTotalTimeoutError,
)  # Import structured deadline exceptions

from backend.app.db.database import initialize_database  # Import database initialization

from backend.app.repositories.conversation_repository import ConversationRepository  # Import the persistent repository

from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationMessageRequest,
)  # Import conversation schemas

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
)  # Import structured streaming events

from backend.app.services.conversation_service import ConversationService  # Import context management

from backend.app.services.conversation_stream_service import ConversationStreamService  # Import persistent streaming

from backend.app.services.ollama_stream_service import OllamaStreamService  # Import deadline-protected inference

from backend.app.services.streaming_metrics_service import StreamingMetricsService  # Import research metrics calculation


def create_service(first=0.05, idle=0.05, total=2.0):  # Construct an isolated streaming service

    policy = StreamingTimeoutPolicy(
        first_text_timeout_seconds=first,
        idle_timeout_seconds=idle,
        total_timeout_seconds=total,
    )  # Configure short deterministic test deadlines

    return OllamaStreamService(
        deadline_policy=policy
    )  # Return the configured inference service


async def collect_events(service):  # Collect all generated inference events

    return [
        event
        async for event in service.stream_chat(
            model="qwen2.5:3b",
            messages=[{"role": "user", "content": "Hello"}],
        )
    ]  # Consume the protected asynchronous stream


async def slow_first_text(**kwargs):  # Simulate delayed initial generation

    await asyncio.sleep(1)  # Wait beyond the first-text deadline

    yield StreamChunkEvent(
        content="Late",
        chunk_index=1,
        elapsed_seconds=1.0,
    )  # Produce a delayed text fragment


async def stalled_stream(**kwargs):  # Simulate stalled generation

    yield StreamChunkEvent(
        content="Hello",
        chunk_index=1,
        elapsed_seconds=0.0,
    )  # Produce the first text immediately

    await asyncio.sleep(1)  # Stall the inference stream

    yield StreamChunkEvent(
        content=" Late",
        chunk_index=2,
        elapsed_seconds=1.0,
    )  # Produce text after the idle deadline


async def successful_stream(**kwargs):  # Simulate successful inference

    yield StreamChunkEvent(
        content="Hello",
        chunk_index=1,
        elapsed_seconds=0.0,
    )  # Produce the first text fragment

    yield StreamChunkEvent(
        content=" VoxEval AI",
        chunk_index=2,
        elapsed_seconds=0.01,
    )  # Produce the second text fragment

    yield StreamCompletionEvent(
        model="qwen2.5:3b",
        response="Hello VoxEval AI",
        chunk_count=2,
        ttft_approximation_seconds=0.0,
        total_latency_seconds=0.02,
        completion_reason="stop",
        raw_metrics={
            "eval_count": 10,
            "eval_duration": 10_000_000,
            "total_duration": 20_000_000,
        },
    )  # Produce a valid completion event


def parse_events(response):  # Decode SSE responses

    events = []  # Initialize the event collection

    for line in response.text.splitlines():  # Process individual SSE lines

        if line.startswith("data: "):  # Detect serialized event data

            events.append(
                json.loads(line[6:])
            )  # Decode and preserve the event

    return events  # Return the structured SSE events


@pytest.fixture
def persistent_environment(tmp_path):  # Create an isolated persistent streaming environment

    db_path = tmp_path / "integration.db"  # Define a temporary database

    initialize_database(db_path)  # Create the required database tables

    repository = ConversationRepository(db_path)  # Create the isolated repository

    context_service = ConversationService(
        repository,
        AsyncMock(),
    )  # Create the existing conversation context builder

    stream_service = create_service()  # Create the deadline-protected inference service

    conversation_service = ConversationStreamService(
        repository=repository,
        context_service=context_service,
        stream_service=stream_service,
        metrics_service=StreamingMetricsService(),
    )  # Create the actual persistent streaming service

    conversation = repository.create_conversation(
        ConversationCreate(title="Timeout Integration Test")
    )  # Create an isolated test conversation

    return repository, stream_service, conversation_service, conversation["id"]  # Return the test environment


def test_integrated_first_text_timeout(monkeypatch):

    service = create_service()  # Create the protected streaming service

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        slow_first_text,
    )  # Simulate delayed inference

    with pytest.raises(FirstTextTimeoutError):  # Expect the first-text deadline to expire

        asyncio.run(collect_events(service))  # Execute the protected stream


def test_integrated_idle_timeout(monkeypatch):

    service = create_service()  # Create the protected streaming service

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        stalled_stream,
    )  # Simulate stalled generation

    with pytest.raises(StreamIdleTimeoutError):  # Expect the idle deadline to expire

        asyncio.run(collect_events(service))  # Execute the protected stream


def test_integrated_total_timeout(monkeypatch):

    service = create_service(
        first=0.2,
        idle=0.2,
        total=0.2,
    )  # Configure an overall inference deadline

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        stalled_stream,
    )  # Simulate prolonged inference

    with pytest.raises(StreamTotalTimeoutError):  # Expect the total deadline to expire

        asyncio.run(collect_events(service))  # Execute the protected stream


def test_integrated_success(monkeypatch):

    service = create_service()  # Create the protected streaming service

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        successful_stream,
    )  # Simulate successful inference

    events = asyncio.run(collect_events(service))  # Collect all protected streaming events

    assert len(events) == 3  # Verify the expected event count

    assert events[-1].response == "Hello VoxEval AI"  # Verify successful completion


def test_timeout_resource_cleanup(monkeypatch):

    released = []  # Track upstream resource cleanup

    async def source(**kwargs):

        try:

            await asyncio.sleep(1)  # Simulate delayed generation

            yield StreamChunkEvent(
                content="Late",
                chunk_index=1,
                elapsed_seconds=1.0,
            )  # Define a delayed response

        finally:

            released.append(True)  # Record upstream generator cleanup

    service = create_service()  # Create the protected streaming service

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        source,
    )  # Inject the simulated upstream generator

    with pytest.raises(FirstTextTimeoutError):  # Expect inference cancellation

        asyncio.run(collect_events(service))  # Execute the timed-out inference

    assert released == [True]  # Verify that the upstream generator was closed


def test_early_consumer_close(monkeypatch):

    released = []  # Track upstream cleanup

    async def source(**kwargs):

        try:

            yield StreamChunkEvent(
                content="Hello",
                chunk_index=1,
                elapsed_seconds=0.0,
            )  # Produce the first response fragment

            await asyncio.sleep(10)  # Simulate continued generation

        finally:

            released.append(True)  # Record generator cleanup

    async def run():

        service = create_service()  # Create the protected inference service

        monkeypatch.setattr(
            service,
            "_stream_chat_uncontrolled",
            source,
        )  # Inject the simulated stream

        stream = service.stream_chat(
            model="qwen2.5:3b",
            messages=[{"role": "user", "content": "Hello"}],
        )  # Start the protected stream

        try:

            event = await anext(stream)  # Retrieve the first text fragment

            assert event.content == "Hello"  # Verify initial generation

        finally:

            await stream.aclose()  # Simulate early consumer interruption

    asyncio.run(run())  # Execute the interruption experiment

    assert released == [True]  # Verify upstream resource cleanup


def test_persistent_first_timeout_no_storage(
    monkeypatch,
    persistent_environment,
):

    repository, service, conversation_service, conversation_id = persistent_environment  # Retrieve the isolated environment

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        slow_first_text,
    )  # Simulate a first-text timeout

    async def run():

        async for event in conversation_service.stream_message(
            conversation_id,
            ConversationMessageRequest(prompt="Hello"),
        ):

            pass  # Consume events until the timeout occurs

    with pytest.raises(FirstTextTimeoutError):  # Expect the deadline exception

        asyncio.run(run())  # Execute persistent streaming

    assert repository.get_messages(conversation_id) == []  # Verify that no incomplete turn was stored


def test_persistent_idle_timeout_no_storage(
    monkeypatch,
    persistent_environment,
):

    repository, service, conversation_service, conversation_id = persistent_environment  # Retrieve the isolated environment

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        stalled_stream,
    )  # Simulate stalled generation

    async def run():

        async for event in conversation_service.stream_message(
            conversation_id,
            ConversationMessageRequest(prompt="Hello"),
        ):

            pass  # Consume events until the idle timeout occurs

    with pytest.raises(StreamIdleTimeoutError):  # Expect the idle deadline exception

        asyncio.run(run())  # Execute persistent streaming

    assert repository.get_messages(conversation_id) == []  # Verify atomic database protection


def test_recovery_after_timeout(
    monkeypatch,
    persistent_environment,
):

    repository, service, conversation_service, conversation_id = persistent_environment  # Retrieve the isolated environment

    async def run():

        return [
            event
            async for event in conversation_service.stream_message(
                conversation_id,
                ConversationMessageRequest(prompt="Hello"),
            )
        ]  # Collect persistent streaming events

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        slow_first_text,
    )  # Simulate the initial inference failure

    with pytest.raises(FirstTextTimeoutError):  # Expect the initial timeout

        asyncio.run(run())  # Execute the failed inference

    assert repository.get_messages(conversation_id) == []  # Verify that the failed turn was not stored

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        successful_stream,
    )  # Restore successful inference

    events = asyncio.run(run())  # Execute a new valid request

    assert events[-1].persisted is True  # Verify successful recovery

    assert len(repository.get_messages(conversation_id)) == 2  # Verify that only the successful turn was stored


def test_stateless_http_first_timeout(monkeypatch):

    service = create_service()  # Create a short-deadline inference service

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        slow_first_text,
    )  # Simulate delayed inference

    monkeypatch.setattr(
        streaming_routes,
        "ollama_stream_service",
        service,
    )  # Inject the protected service into the REST router

    app = FastAPI()  # Create an isolated test application

    app.include_router(streaming_routes.router)  # Register the streaming endpoints

    with TestClient(app) as client:

        response = client.post(
            "/api/v1/chat/stream",
            json={"prompt": "Hello"},
        )  # Execute the failing HTTP streaming request

    events = parse_events(response)  # Decode the returned SSE events

    assert response.status_code == 200  # Verify that streaming headers were already sent

    assert events[-1]["code"] == "first_text_timeout"  # Verify the structured timeout code

    assert events[-1]["success"] is False  # Verify application-level failure


def test_stateless_http_idle_timeout(monkeypatch):

    service = create_service()  # Create a short-deadline inference service

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        stalled_stream,
    )  # Simulate stalled generation

    monkeypatch.setattr(
        streaming_routes,
        "ollama_stream_service",
        service,
    )  # Inject the protected service

    app = FastAPI()  # Create an isolated test application

    app.include_router(streaming_routes.router)  # Register the streaming endpoints

    with TestClient(app) as client:

        response = client.post(
            "/api/v1/chat/stream",
            json={"prompt": "Hello"},
        )  # Execute the stalled streaming request

    events = parse_events(response)  # Decode the SSE response

    assert events[-1]["code"] == "stream_idle_timeout"  # Verify the idle timeout code

    assert not any(
        event["event"] == "done" for event in events
    )  # Verify that failed inference cannot report successful completion


def test_persistent_http_timeout(
    monkeypatch,
    persistent_environment,
):

    repository, service, conversation_service, conversation_id = persistent_environment  # Retrieve the isolated environment

    monkeypatch.setattr(
        service,
        "_stream_chat_uncontrolled",
        stalled_stream,
    )  # Simulate stalled persistent inference

    monkeypatch.setattr(
        streaming_routes,
        "conversation_repository",
        repository,
    )  # Inject the isolated database repository

    monkeypatch.setattr(
        streaming_routes,
        "conversation_stream_service",
        conversation_service,
    )  # Inject the protected conversation service

    app = FastAPI()  # Create an isolated test application

    app.include_router(streaming_routes.router)  # Register the streaming endpoints

    with TestClient(app) as client:

        response = client.post(
            f"/api/v1/conversations/{conversation_id}/messages/stream",
            json={"prompt": "Hello"},
        )  # Execute persistent HTTP streaming

    events = parse_events(response)  # Decode the returned SSE events

    assert events[-1]["code"] == "stream_idle_timeout"  # Verify the structured timeout event

    assert repository.get_messages(conversation_id) == []  # Verify that no incomplete conversation was stored
