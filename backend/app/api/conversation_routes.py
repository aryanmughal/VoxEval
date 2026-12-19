
from fastapi import APIRouter, HTTPException, Query, Response, status  # Import FastAPI utilities

from backend.app.repositories.conversation_repository import conversation_repository  # Import the database repository

from backend.app.schemas.conversation import (  # Import conversation validation schemas
    ConversationCreate,
    ConversationUpdate,
    ConversationMessageRequest,
    ConversationResponse,
    ConversationDetail,
    ConversationTurnResponse,
)

from backend.app.services.conversation_service import conversation_service  # Import the multi-turn LLM service

from backend.app.services.ollama_chat_service import OllamaChatError  # Import the LLM inference exception


router = APIRouter(  # Create the conversation REST API router
    prefix="/api/v1/conversations",  # Define the common endpoint prefix
    tags=["Conversations"],  # Group endpoints in Swagger documentation
)


# ============================================================
# API 1: CREATE CONVERSATION
# ============================================================

@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(request: ConversationCreate):

    conversation = conversation_repository.create_conversation(request)  # Create a new conversation in SQLite

    return conversation  # Return the newly created conversation


# ============================================================
# API 2: LIST CONVERSATIONS
# ============================================================

@router.get("")  # Register the conversation listing endpoint
def list_conversations(
    limit: int = Query(default=20, ge=1, le=100),  # Validate the maximum number of results
    offset: int = Query(default=0, ge=0),  # Validate the pagination offset
):

    conversations = conversation_repository.list_conversations(  # Retrieve paginated conversation records
        limit=limit,
        offset=offset,
    )

    return {  # Return conversation records and pagination information
        "success": True,
        "count": len(conversations),
        "limit": limit,
        "offset": offset,
        "conversations": conversations,
    }


# ============================================================
# API 3: RETRIEVE CONVERSATION
# ============================================================

@router.get(
    "/{conversation_id}",
    response_model=ConversationDetail,
)
def get_conversation(conversation_id: str):

    conversation = conversation_repository.get_conversation_detail(conversation_id)  # Retrieve conversation and stored messages

    if conversation is None:  # Check whether the conversation exists

        raise HTTPException(  # Return HTTP 404 for a missing conversation
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    return conversation  # Return complete conversation details


# ============================================================
# API 4: UPDATE CONVERSATION
# ============================================================

@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
)
def update_conversation(
    conversation_id: str,
    request: ConversationUpdate,
):

    updated = conversation_repository.update_conversation(  # Update the conversation title
        conversation_id,
        request,
    )

    if updated is None:  # Check whether the conversation exists

        raise HTTPException(  # Return HTTP 404 for a missing conversation
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    return updated  # Return the updated conversation record


# ============================================================
# API 5: DELETE CONVERSATION
# ============================================================

@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_conversation(conversation_id: str):

    deleted = conversation_repository.delete_conversation(conversation_id)  # Delete conversation and associated messages

    if not deleted:  # Check whether a conversation was deleted

        raise HTTPException(  # Return HTTP 404 for a missing conversation
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)  # Return an empty successful response


# ============================================================
# API 6: RETRIEVE MESSAGE HISTORY
# ============================================================

@router.get("/{conversation_id}/messages")  # Register the message history endpoint
def get_messages(conversation_id: str):

    conversation = conversation_repository.get_conversation_detail(conversation_id)  # Retrieve a consistent conversation snapshot

    if conversation is None:  # Check whether the conversation exists

        raise HTTPException(  # Return HTTP 404 for a missing conversation
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    messages = conversation["messages"]  # Extract the stored conversation history

    return {  # Return all stored conversation messages
        "success": True,
        "conversation_id": conversation_id,
        "count": len(messages),
        "messages": messages,
    }


# ============================================================
# API 7: SEND MESSAGE AND GENERATE AI RESPONSE
# ============================================================

@router.post(
    "/{conversation_id}/messages",
    response_model=ConversationTurnResponse,
)
async def send_message(
    conversation_id: str,
    request: ConversationMessageRequest,
):

    try:  # Begin protected LLM inference processing

        result = await conversation_service.send_message(  # Generate a contextual response and store the conversation turn
            conversation_id,
            request,
        )

        return result  # Return the generated response and performance metrics

    except LookupError as exc:  # Handle missing conversations

        raise HTTPException(  # Return HTTP 404
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        ) from exc

    except OllamaChatError as exc:  # Handle Ollama inference failures

        raise HTTPException(  # Return HTTP 502 for upstream inference failures
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:  # Handle conversation modification conflicts

        if "changed during inference" in str(exc):  # Identify concurrent conversation modifications

            raise HTTPException(  # Return HTTP 409 for a conversation conflict
                status_code=status.HTTP_409_CONFLICT,
                detail="Conversation changed during inference. Please retry.",
            ) from exc

        raise  # Preserve unexpected runtime errors for debugging
