
import asyncio  # Import asynchronous test execution

from contextlib import aclosing  # Import asynchronous generator cleanup

from unittest.mock import AsyncMock  # Import asynchronous mocking utilities

import pytest  # Import the automated testing framework

from backend.app.db.database import initialize_database  # Import database initialization

from backend.app.repositories.conversation_repository import (
    ConversationRepository,
)  # Import the conversation repository

from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
    ConversationMessageRequest,
)  # Import conversation schemas

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
    ConversationStreamStartEvent,
    ConversationStreamCompletionEvent,
)  # Import streaming event schemas

from backend.app.services.conversation_service import (
    ConversationService,
)  # Import the existing conversation service

from backend.app.services.conversation_stream_service import (
    ConversationStreamService,
)  # Import the persistent streaming service

from backend.app.services.streaming_metrics_service import (
    StreamingMetricsService,
)  # Import the research metrics processor

from backend.app.services.ollama_stream_service import (
    OllamaStreamError,
)  # Import the streaming inference exception


class FakeStreamingService:  # Define a deterministic simulated streaming service

    def __init__(self):

        self.calls = []  # Preserve inference requests for context verification

        self.mode = "success"  # Configure successful streaming by default

    async def stream_chat(
        self,
        model,
        messages,
        temperature=0.3,
        max_tokens=256,
    ):

        self.calls.append(
            [message.copy() for message in messages]
        )  # Preserve the supplied conversation context

        yield StreamChunkEvent(
            content="Hello",
            chunk_index=1,
            elapsed_seconds=1.0,
        )  # Deliver the first simulated text chunk

        if self.mode == "failure":  # Simulate an interrupted inference request

            raise OllamaStreamError("Simulated streaming failure.")  # Raise the expected inference exception

        if self.mode == "incomplete":  # Simulate a stream without a completion event

            return  # End the incomplete streaming response

        yield StreamChunkEvent(
            content=" VoxEval AI",
            chunk_index=2,
            elapsed_seconds=1.2,
        )  # Deliver the second simulated text chunk

        response = (
            "Incorrect response"
            if self.mode == "invalid_metrics"
            else "Hello VoxEval AI"
        )  # Optionally simulate inconsistent completion data

        yield StreamCompletionEvent(
            model=model,
            response=response,
            chunk_count=2,
            ttft_approximation_seconds=1.0,
            total_latency_seconds=2.0,
            completion_reason="stop",
            raw_metrics={
                "total_duration": 1_800_000_000,
                "load_duration": 100_000_000,
                "prompt_eval_count": 20,
                "prompt_eval_duration": 500_000_000,
                "eval_count": 10,
                "eval_duration": 1_000_000_000,
            },
        )  # Deliver the simulated completion event


@pytest.fixture  # Create an isolated streaming environment for every test
def environment(tmp_path):

    db_path = tmp_path / "conversation_stream_test.db"  # Define the temporary test database

    initialize_database(db_path)  # Initialize the database tables

    repository = ConversationRepository(db_path)  # Create the isolated repository

    fake_stream = FakeStreamingService()  # Create the simulated streaming inference service

    context_service = ConversationService(
        repository=repository,
        chat_service=AsyncMock(),
    )  # Create the existing conversation context builder

    service = ConversationStreamService(
        repository=repository,
        context_service=context_service,
        stream_service=fake_stream,
        metrics_service=StreamingMetricsService(),
    )  # Create the actual persistent streaming service

    conversation = repository.create_conversation(
        ConversationCreate(
            title="Streaming Test",
            model="qwen2.5:3b",
            system_prompt="You are a research assistant.",
        )
    )  # Create a test conversation

    return repository, service, fake_stream, conversation["id"]  # Return the isolated testing resources


async def collect_events(service, conversation_id, prompt):

    stream = service.stream_message(
        conversation_id,
        ConversationMessageRequest(prompt=prompt),
    )  # Create a streaming conversation request

    async with aclosing(stream) as events:  # Ensure proper generator cleanup

        return [event async for event in events]  # Collect all generated events


def test_stream_start_event(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    events = asyncio.run(
        collect_events(service, conversation_id, "Hello")
    )  # Execute a simulated streaming conversation

    assert isinstance(events[0], ConversationStreamStartEvent)  # Verify the initial event type

    assert events[0].conversation_id == conversation_id  # Verify the conversation identifier

    assert events[0].context_messages == 2  # Verify the initial context size


def test_stream_chunk_sequence(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    events = asyncio.run(
        collect_events(service, conversation_id, "Hello")
    )  # Execute a simulated conversation

    chunks = [
        event for event in events
        if isinstance(event, StreamChunkEvent)
    ]  # Extract generated text events

    assert [chunk.chunk_index for chunk in chunks] == [1, 2]  # Verify sequential chunk delivery

    assert "".join(chunk.content for chunk in chunks) == "Hello VoxEval AI"  # Verify response reconstruction


def test_successful_completion(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    events = asyncio.run(
        collect_events(service, conversation_id, "Hello")
    )  # Execute a successful conversation stream

    completion = events[-1]  # Retrieve the final streaming event

    assert isinstance(completion, ConversationStreamCompletionEvent)  # Verify the completion event type

    assert completion.success is True  # Verify successful inference

    assert completion.persisted is True  # Verify successful database persistence

    assert completion.metrics.tokens_per_second == pytest.approx(10.0)  # Verify generation throughput


def test_atomic_message_persistence(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    events = asyncio.run(
        collect_events(service, conversation_id, "Research question")
    )  # Execute one complete streaming turn

    history = repository.get_messages(conversation_id)  # Retrieve stored conversation messages

    assert len(history) == 2  # Verify that both messages were stored

    assert history[0]["content"] == "Research question"  # Verify the stored user prompt

    assert history[1]["content"] == "Hello VoxEval AI"  # Verify the stored assistant response

    assert history[0]["id"] == events[-1].user_message_id  # Verify the user message identifier

    assert history[1]["id"] == events[-1].assistant_message_id  # Verify the assistant message identifier


def test_multi_turn_context(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    first = asyncio.run(
        collect_events(service, conversation_id, "My project is VoxEval AI.")
    )  # Execute the first streaming turn

    second = asyncio.run(
        collect_events(service, conversation_id, "What is my project?")
    )  # Execute a contextual follow-up turn

    assert first[-1].context_messages == 2  # Verify the initial context size

    assert second[-1].context_messages == 4  # Verify progressive context retention

    assert fake_stream.calls[1][1]["content"] == "My project is VoxEval AI."  # Verify the earlier prompt reached inference

    assert len(repository.get_messages(conversation_id)) == 4  # Verify both completed turns were stored


def test_missing_conversation(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    with pytest.raises(LookupError, match="Conversation not found"):  # Expect an invalid conversation error

        asyncio.run(
            collect_events(service, "missing-id", "Hello")
        )  # Attempt to stream into a missing conversation

    assert fake_stream.calls == []  # Verify that inference was not invoked


def test_streaming_failure_no_partial_turn(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    fake_stream.mode = "failure"  # Configure an interrupted inference request

    with pytest.raises(OllamaStreamError):  # Expect the streaming failure

        asyncio.run(
            collect_events(service, conversation_id, "Hello")
        )  # Execute the failing streaming request

    assert repository.get_messages(conversation_id) == []  # Verify that no partial turn was stored


def test_incomplete_stream_no_persistence(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    fake_stream.mode = "incomplete"  # Configure a stream without completion

    with pytest.raises(OllamaStreamError, match="without completion"):  # Expect incomplete stream rejection

        asyncio.run(
            collect_events(service, conversation_id, "Hello")
        )  # Execute the incomplete stream

    assert repository.get_messages(conversation_id) == []  # Verify that no messages were stored


def test_invalid_metrics_no_persistence(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    fake_stream.mode = "invalid_metrics"  # Configure inconsistent response reconstruction

    with pytest.raises(ValueError, match="reconstruction mismatch"):  # Expect metrics validation failure

        asyncio.run(
            collect_events(service, conversation_id, "Hello")
        )  # Execute the invalid streaming experiment

    assert repository.get_messages(conversation_id) == []  # Verify that invalid research data was not stored


def test_early_stream_close(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    async def interrupt():

        stream = service.stream_message(
            conversation_id,
            ConversationMessageRequest(prompt="Hello"),
        )  # Create the conversation stream

        async with aclosing(stream) as events:  # Ensure early generator cleanup

            await anext(events)  # Receive the start event

            chunk = await anext(events)  # Receive the first generated text chunk

            assert isinstance(chunk, StreamChunkEvent)  # Verify that text generation began

    asyncio.run(interrupt())  # Close the stream before inference completion

    assert repository.get_messages(conversation_id) == []  # Verify that the interrupted turn was not stored


def test_stale_conversation_rejected(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    async def modify_during_stream():

        stream = service.stream_message(
            conversation_id,
            ConversationMessageRequest(prompt="Hello"),
        )  # Create a streaming conversation request

        async with aclosing(stream) as events:  # Manage the streaming generator

            await anext(events)  # Receive the start event

            await anext(events)  # Receive the first generated text chunk

            repository.update_conversation(
                conversation_id,
                ConversationUpdate(title="Modified during inference"),
            )  # Simulate a concurrent conversation modification

            async for event in events:  # Continue consuming the stale streaming request

                pass  # Consume events until persistence rejects the stale revision

    with pytest.raises(RuntimeError, match="changed during inference"):  # Expect concurrent modification rejection

        asyncio.run(modify_during_stream())  # Execute the conflicting conversation operation

    assert repository.get_messages(conversation_id) == []  # Verify that no stale messages were stored


def test_stream_metrics_persistence(environment):

    repository, service, fake_stream, conversation_id = environment  # Retrieve the test environment

    events = asyncio.run(
        collect_events(service, conversation_id, "Hello")
    )  # Execute a completed streaming turn

    history = repository.get_messages(conversation_id)  # Retrieve the stored messages

    assistant = history[1]  # Select the stored assistant message

    assert assistant["latency_seconds"] == pytest.approx(2.0)  # Verify persisted total latency

    assert assistant["generated_tokens"] == 10  # Verify persisted generated token count

    assert assistant["tokens_per_second"] == pytest.approx(10.0)  # Verify persisted generation throughput

    assert events[-1].metrics.ttft_approximation_seconds == pytest.approx(1.0)  # Verify TTFT in the completion event
