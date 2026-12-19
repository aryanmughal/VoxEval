
from typing import Literal  # Import support for restricting values to predefined options

from pydantic import BaseModel, Field, ConfigDict  # Import data validation utilities


class ConversationCreate(BaseModel):  # Define the schema for creating a conversation

    model_config = ConfigDict(str_strip_whitespace=True)  # Remove surrounding whitespace from strings

    title: str = Field(  # Define the conversation title
        default="New Conversation",  # Provide a default title
        min_length=1,  # Prevent empty titles
        max_length=200,  # Limit the title length
    )

    model: str | None = Field(  # Define the optional language model
        default=None,  # Use the application default when omitted
        min_length=1,  # Prevent empty model names
        max_length=100,  # Limit the model name length
    )

    system_prompt: str = Field(  # Define the instructions given to the AI assistant
        default="You are a helpful, accurate and concise AI assistant.",
        min_length=1,  # Prevent an empty system prompt
        max_length=5000,  # Limit the system prompt length
    )


class ConversationUpdate(BaseModel):  # Define the schema for updating a conversation

    model_config = ConfigDict(str_strip_whitespace=True)  # Remove surrounding whitespace

    title: str = Field(  # Define the updated conversation title
        min_length=1,  # Require a nonempty title
        max_length=200,  # Limit the maximum title length
    )


class ConversationResponse(BaseModel):  # Define the conversation response structure

    id: str  # Store the unique conversation identifier

    title: str  # Store the conversation title

    model: str  # Store the selected language model

    system_prompt: str  # Store the assistant's system instructions

    created_at: str  # Store the conversation creation timestamp

    updated_at: str  # Store the most recent modification timestamp


class MessageCreate(BaseModel):  # Define the schema for creating a conversation message

    role: Literal["system", "user", "assistant"]  # Restrict the permitted message roles

    content: str = Field(min_length=1, max_length=50000)  # Validate the message content

    model: str | None = None  # Store the model associated with the message

    latency_seconds: float | None = Field(default=None, ge=0)  # Store response latency

    generated_tokens: int | None = Field(default=None, ge=0)  # Store the generated token count

    tokens_per_second: float | None = Field(default=None, ge=0)  # Store generation throughput


class MessageResponse(BaseModel):  # Define the response structure for stored messages

    id: str  # Store the unique message identifier

    conversation_id: str  # Store the associated conversation identifier

    role: Literal["system", "user", "assistant"]  # Store the message role

    content: str  # Store the message text

    model: str | None = None  # Store the language model name

    latency_seconds: float | None = None  # Store the measured response latency

    generated_tokens: int | None = None  # Store the generated token count

    tokens_per_second: float | None = None  # Store generation throughput

    created_at: str  # Store the message creation timestamp


class ConversationDetail(ConversationResponse):  # Extend the conversation response with message history

    messages: list[MessageResponse] = Field(default_factory=list)  # Store all associated messages


class ConversationMessageRequest(BaseModel):  # Define the request for a new conversation turn

    model_config = ConfigDict(str_strip_whitespace=True)  # Remove surrounding whitespace

    prompt: str = Field(min_length=1, max_length=10000)  # Validate the user prompt

    temperature: float = Field(default=0.3, ge=0.0, le=2.0)  # Validate model randomness

    max_tokens: int = Field(default=256, ge=1, le=4096)  # Validate the generation token limit


class ConversationMetrics(BaseModel):  # Define the inference performance metrics

    response_time_seconds: float = Field(ge=0)  # Store total measured request latency

    generation_time_seconds: float = Field(ge=0)  # Store model token generation duration

    model_load_time_seconds: float = Field(ge=0)  # Store model loading duration

    prompt_tokens: int = Field(ge=0)  # Store processed input tokens

    generated_tokens: int = Field(ge=0)  # Store generated output tokens

    tokens_per_second: float = Field(ge=0)  # Store generation throughput

    total_duration_seconds: float = Field(ge=0)  # Store Ollama's reported total duration


class ConversationTurnResponse(BaseModel):  # Define the response for a complete conversation turn

    conversation_id: str  # Store the conversation identifier

    model: str  # Store the language model name

    prompt: str  # Store the current user prompt

    response: str  # Store the generated assistant response

    context_messages: int  # Store the number of messages supplied to the model

    user_message_id: str  # Store the saved user message identifier

    assistant_message_id: str  # Store the saved assistant message identifier

    metrics: ConversationMetrics  # Store actual inference performance metrics

    success: bool = True  # Indicate successful conversation processing
