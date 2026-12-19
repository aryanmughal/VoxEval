
from typing import Literal  # Import restricted literal value types

from pydantic import BaseModel, Field  # Import schema validation utilities


class StreamChunkEvent(BaseModel):  # Define an individual generated text event

    event: Literal["chunk"] = "chunk"  # Identify this event as a text chunk

    content: str = Field(min_length=1)  # Store the generated text fragment

    chunk_index: int = Field(ge=1)  # Store the sequential chunk number

    elapsed_seconds: float = Field(ge=0)  # Store elapsed time since inference started


class StreamCompletionEvent(BaseModel):  # Define the final streaming completion event

    event: Literal["done"] = "done"  # Identify successful stream completion

    model: str  # Store the language model identifier

    response: str  # Store the reconstructed complete response

    chunk_count: int = Field(ge=1)  # Store the total number of text chunks

    ttft_approximation_seconds: float = Field(ge=0)  # Store first-text latency

    total_latency_seconds: float = Field(ge=0)  # Store total streaming latency

    completion_reason: str = "unknown"  # Store the model termination reason

    raw_metrics: dict = Field(default_factory=dict)  # Preserve original Ollama inference metrics


StreamEvent = StreamChunkEvent | StreamCompletionEvent  # Define the supported streaming event types


class StreamingResearchMetrics(BaseModel):  # Define normalized streaming research measurements

    model: str  # Store the evaluated language model

    ttft_approximation_seconds: float = Field(ge=0)  # Store observable first-text latency

    total_latency_seconds: float = Field(ge=0)  # Store total client-observed latency

    server_total_duration_seconds: float | None = Field(default=None, ge=0)  # Store Ollama's total duration

    model_load_time_seconds: float | None = Field(default=None, ge=0)  # Store model loading duration

    prompt_processing_seconds: float | None = Field(default=None, ge=0)  # Store prompt processing duration

    generation_time_seconds: float | None = Field(default=None, ge=0)  # Store model generation duration

    prompt_tokens: int | None = Field(default=None, ge=0)  # Store processed prompt tokens

    generated_tokens: int | None = Field(default=None, ge=0)  # Store generated token count

    tokens_per_second: float | None = Field(default=None, ge=0)  # Store generation throughput

    chunk_count: int = Field(ge=1)  # Store received text chunk count

    inter_chunk_samples: int = Field(ge=0)  # Store the number of measured chunk intervals

    mean_inter_chunk_seconds: float | None = Field(default=None, ge=0)  # Store mean interval

    median_inter_chunk_seconds: float | None = Field(default=None, ge=0)  # Store median interval

    p95_inter_chunk_seconds: float | None = Field(default=None, ge=0)  # Store the 95th percentile interval

    max_inter_chunk_seconds: float | None = Field(default=None, ge=0)  # Store the maximum interval

    client_server_duration_difference_seconds: float | None = None  # Store the signed timing difference

    response_characters: int = Field(ge=1)  # Store generated response length

    completion_reason: str  # Store the model termination reason

    response_truncated: bool | None = None  # Identify token-limit termination when known

    streaming_success: bool = True  # Indicate successful stream completion


class ConversationStreamStartEvent(BaseModel):  # Define the conversation streaming start event

    event: Literal["start"] = "start"  # Identify the beginning of a conversation stream

    conversation_id: str  # Store the active conversation identifier

    model: str  # Store the selected language model

    context_messages: int = Field(ge=2)  # Store the number of messages supplied to the LLM


class ConversationStreamCompletionEvent(BaseModel):  # Define a successfully persisted streaming turn

    event: Literal["done"] = "done"  # Identify successful completion

    conversation_id: str  # Store the conversation identifier

    model: str  # Store the evaluated language model

    prompt: str  # Store the original user prompt

    response: str  # Store the reconstructed assistant response

    context_messages: int = Field(ge=2)  # Store the context size

    user_message_id: str  # Store the persisted user message identifier

    assistant_message_id: str  # Store the persisted assistant message identifier

    metrics: StreamingResearchMetrics  # Store normalized streaming research metrics

    persisted: bool = True  # Confirm successful database persistence

    success: bool = True  # Confirm successful conversation completion


ConversationStreamEvent = (  # Define all supported conversation streaming events

    ConversationStreamStartEvent

    | StreamChunkEvent

    | ConversationStreamCompletionEvent

)
