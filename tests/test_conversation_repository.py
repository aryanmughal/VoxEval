
import sqlite3  # Import SQLite database exception classes

import pytest  # Import the automated testing framework

from pydantic import ValidationError  # Import schema validation exceptions

from backend.app.db.database import initialize_database  # Import database initialization

from backend.app.repositories.conversation_repository import ConversationRepository  # Import the repository class

from backend.app.schemas.conversation import (  # Import the required data schemas
    ConversationCreate,
    ConversationUpdate,
    MessageCreate,
)


@pytest.fixture  # Define an isolated repository fixture
def repository(tmp_path):

    db_path = tmp_path / "test_repository.db"  # Define a temporary database location

    initialize_database(db_path)  # Initialize the temporary database

    return ConversationRepository(db_path)  # Return an isolated repository instance


@pytest.fixture  # Define a reusable sample conversation fixture
def conversation(repository):

    return repository.create_conversation(  # Create a sample conversation for testing
        ConversationCreate(
            title="Test Conversation",  # Define the sample title
            model="qwen2.5:3b",  # Define the sample language model
        )
    )


def test_create_conversation(repository):  # Test conversation creation

    result = repository.create_conversation(  # Create a new conversation
        ConversationCreate(title="AI Research")
    )

    assert result["id"]  # Verify that a unique identifier was generated

    assert result["title"] == "AI Research"  # Verify the stored conversation title

    assert result["created_at"]  # Verify that a creation timestamp exists


def test_get_conversation(repository, conversation):  # Test conversation retrieval

    result = repository.get_conversation(conversation["id"])  # Retrieve the stored conversation

    assert result["id"] == conversation["id"]  # Verify the conversation identifier

    assert result["title"] == "Test Conversation"  # Verify the stored title


def test_missing_conversation(repository):  # Test retrieval of an unknown conversation

    result = repository.get_conversation("nonexistent-id")  # Request an invalid identifier

    assert result is None  # Verify that missing records return None


def test_list_conversations(repository):  # Test conversation listing

    repository.create_conversation(ConversationCreate(title="Conversation One"))  # Create the first record

    repository.create_conversation(ConversationCreate(title="Conversation Two"))  # Create the second record

    result = repository.list_conversations()  # Retrieve all conversations

    assert len(result) == 2  # Verify the total number of records


def test_pagination(repository):  # Test conversation pagination

    for index in range(5):  # Generate five sample conversations

        repository.create_conversation(  # Store each sample conversation
            ConversationCreate(title=f"Conversation {index}")
        )

    first_page = repository.list_conversations(limit=2, offset=0)  # Retrieve the first page

    second_page = repository.list_conversations(limit=2, offset=2)  # Retrieve the second page

    assert len(first_page) == 2  # Verify the first page size

    assert len(second_page) == 2  # Verify the second page size

    assert {item["id"] for item in first_page}.isdisjoint(  # Verify that the pages contain different records
        {item["id"] for item in second_page}
    )


def test_update_conversation(repository, conversation):  # Test conversation updates

    result = repository.update_conversation(  # Update the sample conversation
        conversation["id"],
        ConversationUpdate(title="Updated Research Discussion"),
    )

    assert result["title"] == "Updated Research Discussion"  # Verify the updated title


def test_delete_conversation(repository, conversation):  # Test conversation deletion

    result = repository.delete_conversation(conversation["id"])  # Delete the sample conversation

    assert result is True  # Verify successful deletion

    assert repository.get_conversation(conversation["id"]) is None  # Verify that the record no longer exists


def test_add_message(repository, conversation):  # Test message creation

    result = repository.add_message(  # Add a sample user message
        conversation["id"],
        MessageCreate(role="user", content="Hello AI"),
    )

    assert result["conversation_id"] == conversation["id"]  # Verify the conversation relationship

    assert result["content"] == "Hello AI"  # Verify the stored message text

    assert result["role"] == "user"  # Verify the stored message role


def test_message_history(repository, conversation):  # Test chronological message history

    repository.add_message(  # Store a sample user message
        conversation["id"],
        MessageCreate(role="user", content="What is AI?"),
    )

    repository.add_message(  # Store a simulated assistant response
        conversation["id"],
        MessageCreate(role="assistant", content="AI means Artificial Intelligence."),
    )

    messages = repository.get_messages(conversation["id"])  # Retrieve the message history

    assert len(messages) == 2  # Verify the number of messages

    assert messages[0]["role"] == "user"  # Verify the first message role

    assert messages[1]["role"] == "assistant"  # Verify the second message role


def test_conversation_detail(repository, conversation):  # Test complete conversation retrieval

    repository.add_message(  # Add a sample message
        conversation["id"],
        MessageCreate(role="user", content="Research question"),
    )

    result = repository.get_conversation_detail(conversation["id"])  # Retrieve the complete conversation

    assert result["id"] == conversation["id"]  # Verify the conversation identifier

    assert len(result["messages"]) == 1  # Verify the attached message history


def test_message_metrics(repository, conversation):  # Test performance metric storage

    result = repository.add_message(  # Store a simulated assistant response with metrics
        conversation["id"],
        MessageCreate(
            role="assistant",  # Define the assistant role
            content="Test response",  # Define sample response text
            model="qwen2.5:3b",  # Define the example model
            latency_seconds=5.5,  # Define illustrative latency
            generated_tokens=30,  # Define an illustrative token count
            tokens_per_second=6.0,  # Define illustrative throughput
        ),
    )

    assert result["latency_seconds"] == 5.5  # Verify stored latency

    assert result["generated_tokens"] == 30  # Verify stored token count

    assert result["tokens_per_second"] == 6.0  # Verify stored throughput


def test_repository_cascade_delete(repository, conversation):  # Test message deletion through the repository

    repository.add_message(  # Store a message belonging to the conversation
        conversation["id"],
        MessageCreate(role="user", content="Temporary message"),
    )

    repository.delete_conversation(conversation["id"])  # Delete the parent conversation

    assert repository.get_messages(conversation["id"]) == []  # Verify automatic message deletion


def test_invalid_message_reference(repository):  # Test rejection of orphan messages

    with pytest.raises(sqlite3.IntegrityError):  # Expect a foreign key constraint violation

        repository.add_message(  # Attempt to store a message for a nonexistent conversation
            "invalid-conversation-id",
            MessageCreate(role="user", content="Invalid message"),
        )


def test_invalid_message_role():  # Test message role validation

    with pytest.raises(ValidationError):  # Expect Pydantic to reject the invalid role

        MessageCreate(role="unknown", content="Invalid role")  # Supply an unsupported message role


def test_parameterized_query(repository):  # Test safe handling of SQL-like user input

    title = "Research'; DROP TABLE conversations; --"  # Define harmless SQL-like test input

    result = repository.create_conversation(  # Store the input as ordinary conversation data
        ConversationCreate(title=title)
    )

    assert result["title"] == title  # Verify that the text was stored without modification

    assert len(repository.list_conversations()) == 1  # Verify that the database table remains accessible
