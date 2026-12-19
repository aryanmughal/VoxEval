
import asyncio  # Import asynchronous execution utilities

from unittest.mock import AsyncMock  # Import tools for simulating asynchronous inference

import pytest  # Import the automated testing framework

from pydantic import ValidationError  # Import schema validation exceptions

from backend.app.db.database import initialize_database, get_db_connection  # Import database utilities

from backend.app.repositories.conversation_repository import ConversationRepository  # Import the repository class

from backend.app.schemas.conversation import ConversationCreate, ConversationMessageRequest, ConversationUpdate, MessageCreate  # Import conversation schemas

from backend.app.services.conversation_service import ConversationService  # Import the conversation service

from backend.app.services.ollama_chat_service import OllamaChatError  # Import the inference exception


@pytest.fixture  # Define an isolated conversation testing environment
def setup_service(tmp_path):

    db_path = tmp_path / "service_test.db"  # Define the temporary database path

    initialize_database(db_path)  # Initialize the temporary database

    repository = ConversationRepository(db_path)  # Create an isolated repository

    mock_chat = AsyncMock()  # Create a simulated asynchronous inference service

    mock_chat.chat.return_value = {  # Define a simulated successful inference response
        "model": "qwen2.5:3b",
        "response": "This is a simulated AI response.",
        "metrics": {
            "response_time_seconds": 2.5,
            "generation_time_seconds": 2.0,
            "model_load_time_seconds": 0.1,
            "prompt_tokens": 20,
            "generated_tokens": 10,
            "tokens_per_second": 5.0,
            "total_duration_seconds": 2.4,
        },
    }

    service = ConversationService(repository, mock_chat)  # Create the conversation service with simulated inference

    conversation = repository.create_conversation(  # Create a sample conversation
        ConversationCreate(title="Test Conversation", model="qwen2.5:3b")
    )

    return repository, service, conversation, mock_chat  # Return the isolated test components


def test_first_turn(setup_service):  # Test the first conversation turn

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    result = asyncio.run(service.send_message(  # Process the first conversation message
        conversation["id"],
        ConversationMessageRequest(prompt="Hello AI"),
    ))

    assert result.success is True  # Verify successful conversation processing

    assert result.context_messages == 2  # Verify the system prompt and user message

    assert len(repository.get_messages(conversation["id"])) == 2  # Verify atomic message storage


def test_multi_turn_context(setup_service):  # Test conversation history propagation

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    asyncio.run(service.send_message(  # Execute the first conversation turn
        conversation["id"],
        ConversationMessageRequest(prompt="My project is VoxEval AI."),
    ))

    result = asyncio.run(service.send_message(  # Execute the second conversation turn
        conversation["id"],
        ConversationMessageRequest(prompt="What is my project name?"),
    ))

    messages = mock_chat.chat.call_args.kwargs["messages"]  # Inspect the actual context supplied to the simulated model

    assert result.context_messages == 4  # Verify correct context growth

    assert messages[1]["content"] == "My project is VoxEval AI."  # Verify that previous user input is preserved

    assert messages[2]["role"] == "assistant"  # Verify that the previous assistant response is preserved

    assert len(repository.get_messages(conversation["id"])) == 4  # Verify both complete turns were stored


def test_system_prompt(setup_service):  # Test system instruction propagation

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    asyncio.run(service.send_message(  # Execute a conversation turn
        conversation["id"],
        ConversationMessageRequest(prompt="Hello"),
    ))

    messages = mock_chat.chat.call_args.kwargs["messages"]  # Retrieve the supplied model context

    assert messages[0]["role"] == "system"  # Verify the system message role

    assert messages[0]["content"] == conversation["system_prompt"]  # Verify the stored system instructions


def test_missing_conversation(setup_service):  # Test an invalid conversation identifier

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    with pytest.raises(LookupError):  # Expect a missing conversation exception

        asyncio.run(service.send_message(  # Attempt to process an invalid conversation
            "invalid-id",
            ConversationMessageRequest(prompt="Hello"),
        ))

    mock_chat.chat.assert_not_called()  # Verify that no unnecessary inference occurred


def test_failed_inference_no_partial_turn(setup_service):  # Test database consistency after inference failure

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    mock_chat.chat.side_effect = OllamaChatError("Simulated failure")  # Simulate an inference error

    with pytest.raises(OllamaChatError):  # Expect the inference exception

        asyncio.run(service.send_message(  # Attempt a conversation turn
            conversation["id"],
            ConversationMessageRequest(prompt="Hello"),
        ))

    assert repository.get_messages(conversation["id"]) == []  # Verify that no incomplete turn was stored


def test_session_isolation(setup_service):  # Test independent conversation sessions

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    second = repository.create_conversation(  # Create a separate conversation
        ConversationCreate(title="Second Session", model="qwen2.5:3b")
    )

    asyncio.run(service.send_message(  # Store information in the first session
        conversation["id"],
        ConversationMessageRequest(prompt="My secret test word is Alpha."),
    ))

    asyncio.run(service.send_message(  # Process a message in the second session
        second["id"],
        ConversationMessageRequest(prompt="Hello"),
    ))

    messages = mock_chat.chat.call_args.kwargs["messages"]  # Retrieve the second session context

    assert len(messages) == 2  # Verify that no previous session history was included

    assert all("Alpha" not in message["content"] for message in messages)  # Verify that session data remains separate


def test_metrics_storage(setup_service):  # Test inference metric persistence

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    result = asyncio.run(service.send_message(  # Generate a simulated response
        conversation["id"],
        ConversationMessageRequest(prompt="Test metrics"),
    ))

    messages = repository.get_messages(conversation["id"])  # Retrieve the stored conversation

    assert messages[1]["latency_seconds"] == 2.5  # Verify stored simulated latency

    assert messages[1]["generated_tokens"] == 10  # Verify stored simulated token count

    assert result.metrics.tokens_per_second == 5.0  # Verify returned simulated throughput


def test_blank_prompt():  # Test whitespace-only input validation

    with pytest.raises(ValidationError):  # Expect schema validation failure

        ConversationMessageRequest(prompt="   ")  # Supply an invalid blank prompt


def test_invalid_temperature():  # Test invalid inference randomness

    with pytest.raises(ValidationError):  # Expect schema validation failure

        ConversationMessageRequest(prompt="Hello", temperature=3.0)  # Supply an unsupported temperature


def test_history_limit(setup_service):  # Test historical context limiting

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    for index in range(12):  # Create twelve historical conversation turns

        repository.add_message(conversation["id"], MessageCreate(role="user", content=f"Question {index}"))  # Store a user message

        repository.add_message(conversation["id"], MessageCreate(role="assistant", content=f"Answer {index}"))  # Store an assistant response

    detail = repository.get_conversation_detail(conversation["id"])  # Retrieve the complete conversation

    context = service.build_context(detail, "New question")  # Build the limited inference context

    assert len(context) == 22  # Verify twenty historical messages plus system and current user messages

    assert context[1]["content"] == "Question 2"  # Verify that the oldest two turns were excluded


def test_stale_conversation_rejected(setup_service):  # Test conflicting conversation modifications

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    repository.update_conversation(  # Modify the conversation after its original snapshot
        conversation["id"],
        ConversationUpdate(title="Modified Conversation"),
    )

    with pytest.raises(RuntimeError, match="changed during inference"):  # Expect stale conversation rejection

        repository.save_turn(  # Attempt to save a turn using an outdated timestamp
            conversation["id"],
            MessageCreate(role="user", content="Hello"),
            MessageCreate(role="assistant", content="Hi"),
            conversation["updated_at"],
        )

    assert repository.get_messages(conversation["id"]) == []  # Verify that the conflicting turn was not saved


def test_atomic_rollback(setup_service):  # Test rollback when saving the assistant message fails

    repository, service, conversation, mock_chat = setup_service  # Retrieve the test components

    import sqlite3  # Import the SQLite exception class

    with get_db_connection(repository.db_path) as connection:  # Open the temporary test database

        connection.execute(  # Create a test trigger that deliberately rejects assistant messages
            """
            CREATE TRIGGER reject_assistant
            BEFORE INSERT ON messages
            WHEN NEW.role = 'assistant'
            BEGIN
                SELECT RAISE(ABORT, 'Simulated database failure');
            END
            """
        )

    with pytest.raises(sqlite3.IntegrityError):  # Expect the simulated database insertion failure

        repository.save_turn(  # Attempt to save both messages in one transaction
            conversation["id"],
            MessageCreate(role="user", content="Hello"),
            MessageCreate(role="assistant", content="Hi"),
            conversation["updated_at"],
        )

    assert repository.get_messages(conversation["id"]) == []  # Verify that the first insertion was also rolled back
