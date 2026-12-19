
from unittest.mock import AsyncMock  # Import asynchronous mocking utilities

import pytest  # Import the automated testing framework

from fastapi import FastAPI  # Import the FastAPI application class

from fastapi.testclient import TestClient  # Import the HTTP API testing client

from backend.app.api import conversation_routes  # Import the conversation REST API module

from backend.app.db.database import initialize_database  # Import database initialization

from backend.app.repositories.conversation_repository import ConversationRepository  # Import the conversation repository

from backend.app.services.conversation_service import ConversationService  # Import the conversation service

from backend.app.services.ollama_chat_service import OllamaChatError  # Import the inference exception


# ============================================================
# TEST FIXTURE: ISOLATED TESTING ENVIRONMENT
# ============================================================

@pytest.fixture  # Create an independent testing environment for each test
def api_client(tmp_path, monkeypatch):

    db_path = tmp_path / "conversation_api_test.db"  # Define a temporary SQLite database

    initialize_database(db_path)  # Create the required database tables

    repository = ConversationRepository(db_path)  # Create an isolated conversation repository

    mock_chat = AsyncMock()  # Create a simulated asynchronous LLM service

    mock_chat.chat.return_value = {  # Define a predictable simulated AI response

        "model": "qwen2.5:3b",

        "response": "This is a simulated contextual AI response.",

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

    service = ConversationService(repository, mock_chat)  # Create the actual conversation service with mocked inference

    monkeypatch.setattr(
        conversation_routes,
        "conversation_repository",
        repository,
    )  # Replace the production repository with the temporary repository

    monkeypatch.setattr(
        conversation_routes,
        "conversation_service",
        service,
    )  # Replace the production service with the isolated testing service

    app = FastAPI()  # Create a dedicated FastAPI testing application

    app.include_router(conversation_routes.router)  # Register the actual conversation REST endpoints

    with TestClient(app) as client:  # Open the HTTP testing client

        yield client, mock_chat  # Provide the test client and mock LLM to each test


# ============================================================
# HELPER FUNCTION: CREATE A TEST CONVERSATION
# ============================================================

def create_session(client):

    response = client.post(
        "/api/v1/conversations",
        json={
            "title": "API Test Conversation",
            "model": "qwen2.5:3b",
            "system_prompt": "You are a test assistant.",
        },
    )  # Create a conversation through the actual REST API

    assert response.status_code == 201  # Verify successful conversation creation

    return response.json()["id"]  # Return the generated conversation identifier


# ============================================================
# TEST 01: CREATE CONVERSATION
# ============================================================

def test_create_conversation_api(api_client):

    client, mock_chat = api_client  # Retrieve the isolated testing environment

    response = client.post(
        "/api/v1/conversations",
        json={
            "title": "Research Conversation",
            "model": "qwen2.5:3b",
            "system_prompt": "You are a research assistant.",
        },
    )  # Submit a conversation creation request

    assert response.status_code == 201  # Verify HTTP 201 Created

    data = response.json()  # Convert the response into a Python dictionary

    assert data["title"] == "Research Conversation"  # Verify the conversation title

    assert data["model"] == "qwen2.5:3b"  # Verify the selected model

    assert data["id"]  # Verify that a unique identifier exists

    assert data["created_at"]  # Verify the creation timestamp

    mock_chat.chat.assert_not_called()  # Verify that creation does not invoke the LLM


# ============================================================
# TEST 02: LIST CONVERSATIONS
# ============================================================

def test_list_conversations_api(api_client):

    client, _ = api_client  # Retrieve the HTTP test client

    first_id = create_session(client)  # Create the first conversation

    second_id = create_session(client)  # Create the second conversation

    response = client.get("/api/v1/conversations")  # Retrieve all conversations

    assert response.status_code == 200  # Verify successful retrieval

    data = response.json()  # Parse the returned conversation collection

    assert data["count"] == 2  # Verify that two conversations exist

    returned_ids = {item["id"] for item in data["conversations"]}  # Collect returned conversation identifiers

    assert returned_ids == {first_id, second_id}  # Verify both conversations were returned


# ============================================================
# TEST 03: RETRIEVE CONVERSATION
# ============================================================

def test_get_conversation_api(api_client):

    client, _ = api_client  # Retrieve the test client

    conversation_id = create_session(client)  # Create a test conversation

    response = client.get(
        f"/api/v1/conversations/{conversation_id}"
    )  # Retrieve the selected conversation

    assert response.status_code == 200  # Verify successful retrieval

    data = response.json()  # Parse the conversation response

    assert data["id"] == conversation_id  # Verify the correct conversation was returned

    assert data["title"] == "API Test Conversation"  # Verify the conversation title

    assert data["messages"] == []  # Verify that the new conversation has no messages


# ============================================================
# TEST 04: MISSING CONVERSATION
# ============================================================

def test_missing_conversation_api(api_client):

    client, _ = api_client  # Retrieve the test client

    response = client.get(
        "/api/v1/conversations/non-existent-id"
    )  # Request a conversation that does not exist

    assert response.status_code == 404  # Verify HTTP 404 Not Found

    assert response.json()["detail"] == "Conversation not found."  # Verify the error message


# ============================================================
# TEST 05: UPDATE CONVERSATION
# ============================================================

def test_update_conversation_api(api_client):

    client, _ = api_client  # Retrieve the test client

    conversation_id = create_session(client)  # Create a conversation to update

    response = client.patch(
        f"/api/v1/conversations/{conversation_id}",
        json={"title": "Updated Research Title"},
    )  # Submit a conversation title update

    assert response.status_code == 200  # Verify successful update

    assert response.json()["title"] == "Updated Research Title"  # Verify the updated title

    stored = client.get(
        f"/api/v1/conversations/{conversation_id}"
    ).json()  # Retrieve the stored conversation

    assert stored["title"] == "Updated Research Title"  # Verify the update persisted in SQLite


# ============================================================
# TEST 06: DELETE CONVERSATION
# ============================================================

def test_delete_conversation_api(api_client):

    client, _ = api_client  # Retrieve the test client

    conversation_id = create_session(client)  # Create a disposable conversation

    response = client.delete(
        f"/api/v1/conversations/{conversation_id}"
    )  # Delete the selected conversation

    assert response.status_code == 204  # Verify HTTP 204 No Content

    assert response.content == b""  # Verify that the deletion response has no body

    missing = client.get(
        f"/api/v1/conversations/{conversation_id}"
    )  # Attempt to retrieve the deleted conversation

    assert missing.status_code == 404  # Verify the deleted conversation no longer exists


# ============================================================
# TEST 07: EMPTY MESSAGE HISTORY
# ============================================================

def test_empty_message_history(api_client):

    client, _ = api_client  # Retrieve the test client

    conversation_id = create_session(client)  # Create an empty conversation

    response = client.get(
        f"/api/v1/conversations/{conversation_id}/messages"
    )  # Retrieve the message history

    assert response.status_code == 200  # Verify successful retrieval

    data = response.json()  # Parse the returned history

    assert data["count"] == 0  # Verify that no messages exist

    assert data["messages"] == []  # Verify that the message collection is empty


# ============================================================
# TEST 08: SEND MESSAGE
# ============================================================

def test_send_message_api(api_client):

    client, mock_chat = api_client  # Retrieve the client and mock LLM

    conversation_id = create_session(client)  # Create a conversation

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={
            "prompt": "Explain artificial intelligence.",
            "temperature": 0.1,
            "max_tokens": 128,
        },
    )  # Send a message through the REST API

    assert response.status_code == 200  # Verify successful inference

    data = response.json()  # Parse the AI response

    assert data["success"] is True  # Verify the success indicator

    assert data["context_messages"] == 2  # Verify the system prompt and user prompt

    assert data["response"] == "This is a simulated contextual AI response."  # Verify the mocked response

    assert data["metrics"]["generated_tokens"] == 10  # Verify token metrics

    assert data["metrics"]["tokens_per_second"] == 5.0  # Verify throughput metrics

    assert data["user_message_id"]  # Verify the persisted user message identifier

    assert data["assistant_message_id"]  # Verify the persisted assistant message identifier

    mock_chat.chat.assert_awaited_once()  # Verify that asynchronous inference was invoked once


# ============================================================
# TEST 09: MULTI-TURN CONTEXT RETENTION
# ============================================================

def test_multi_turn_api(api_client):

    client, mock_chat = api_client  # Retrieve the client and mock LLM

    conversation_id = create_session(client)  # Create a conversation

    first_prompt = "My research project is called VoxEval AI."  # Define the initial context

    first = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"prompt": first_prompt},
    )  # Submit the first conversation turn

    assert first.status_code == 200  # Verify successful first inference

    assert first.json()["context_messages"] == 2  # Verify the initial context size

    second = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"prompt": "What is my research project called?"},
    )  # Submit a follow-up question

    assert second.status_code == 200  # Verify successful second inference

    assert second.json()["context_messages"] == 4  # Verify that earlier messages were included

    supplied_context = mock_chat.chat.call_args.kwargs["messages"]  # Inspect the actual context supplied to the mock LLM

    assert supplied_context[0]["role"] == "system"  # Verify the system instruction

    assert supplied_context[1]["content"] == first_prompt  # Verify that the original user message was retained

    assert supplied_context[2]["role"] == "assistant"  # Verify that the earlier AI response was retained

    assert supplied_context[3]["role"] == "user"  # Verify that the latest prompt was appended

    assert mock_chat.chat.await_count == 2  # Verify that two inference requests occurred


# ============================================================
# TEST 10: PERSISTENT MESSAGE HISTORY
# ============================================================

def test_message_history_api(api_client):

    client, _ = api_client  # Retrieve the test client

    conversation_id = create_session(client)  # Create a test conversation

    sent = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"prompt": "Hello VoxEval AI"},
    )  # Generate and store one conversation turn

    assert sent.status_code == 200  # Verify successful inference

    response = client.get(
        f"/api/v1/conversations/{conversation_id}/messages"
    )  # Retrieve the persisted message history

    assert response.status_code == 200  # Verify successful history retrieval

    data = response.json()  # Parse the message history

    assert data["count"] == 2  # Verify that both messages were stored

    assert data["messages"][0]["role"] == "user"  # Verify the first message role

    assert data["messages"][0]["content"] == "Hello VoxEval AI"  # Verify the original user prompt

    assert data["messages"][1]["role"] == "assistant"  # Verify the second message role

    assert data["messages"][1]["generated_tokens"] == 10  # Verify that inference metrics were persisted

    assert data["messages"][1]["id"] == sent.json()["assistant_message_id"]  # Verify message identifier consistency


# ============================================================
# TEST 11: BLANK PROMPT VALIDATION
# ============================================================

def test_blank_prompt_api(api_client):

    client, mock_chat = api_client  # Retrieve the client and mock LLM

    conversation_id = create_session(client)  # Create a test conversation

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"prompt": "   "},
    )  # Submit an invalid blank prompt

    assert response.status_code == 422  # Verify request validation failure

    mock_chat.chat.assert_not_called()  # Verify that invalid input never reaches inference


# ============================================================
# TEST 12: INVALID TEMPERATURE
# ============================================================

def test_invalid_temperature_api(api_client):

    client, mock_chat = api_client  # Retrieve the client and mock LLM

    conversation_id = create_session(client)  # Create a test conversation

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={
            "prompt": "Test temperature validation",
            "temperature": 5.0,
        },
    )  # Submit a temperature outside the permitted range

    assert response.status_code == 422  # Verify that invalid temperature is rejected

    mock_chat.chat.assert_not_called()  # Verify that inference was not invoked


# ============================================================
# TEST 13: INVALID PAGINATION
# ============================================================

def test_invalid_pagination_api(api_client):

    client, _ = api_client  # Retrieve the test client

    invalid_limit = client.get(
        "/api/v1/conversations?limit=101"
    )  # Request more than the permitted number of records

    invalid_offset = client.get(
        "/api/v1/conversations?offset=-1"
    )  # Request an invalid negative pagination offset

    assert invalid_limit.status_code == 422  # Verify maximum limit validation

    assert invalid_offset.status_code == 422  # Verify offset validation


# ============================================================
# TEST 14: LLM INFERENCE FAILURE
# ============================================================

def test_inference_failure_api(api_client):

    client, mock_chat = api_client  # Retrieve the client and mock LLM

    conversation_id = create_session(client)  # Create a test conversation

    mock_chat.chat.side_effect = OllamaChatError(
        "Simulated Ollama inference failure."
    )  # Simulate an unavailable or failed LLM inference service

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"prompt": "Test inference failure handling"},
    )  # Submit a message that triggers the simulated failure

    assert response.status_code == 502  # Verify the upstream inference error response

    assert response.json()["detail"] == "Simulated Ollama inference failure."  # Verify the returned error message

    history = client.get(
        f"/api/v1/conversations/{conversation_id}/messages"
    )  # Retrieve history after the failed inference

    assert history.status_code == 200  # Verify that the conversation remains accessible

    assert history.json()["count"] == 0  # Verify that no incomplete conversation turn was stored


# ============================================================
# TEST 15: MESSAGE TO MISSING CONVERSATION
# ============================================================

def test_missing_conversation_message_api(api_client):

    client, mock_chat = api_client  # Retrieve the client and mock LLM

    response = client.post(
        "/api/v1/conversations/non-existent-id/messages",
        json={"prompt": "This conversation does not exist."},
    )  # Submit a message to a missing conversation

    assert response.status_code == 404  # Verify HTTP 404 Not Found

    assert response.json()["detail"] == "Conversation not found."  # Verify the error message

    mock_chat.chat.assert_not_called()  # Verify that unnecessary inference was prevented
