
from collections.abc import AsyncIterator  # Import asynchronous iterator typing

from contextlib import aclosing  # Import asynchronous generator cleanup

from backend.app.repositories.conversation_repository import (
    ConversationRepository,
    conversation_repository,
)  # Import the existing conversation repository

from backend.app.schemas.conversation import (
    ConversationMessageRequest,
    MessageCreate,
)  # Import conversation request and message schemas

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
    ConversationStreamStartEvent,
    ConversationStreamCompletionEvent,
    ConversationStreamEvent,
)  # Import streaming event schemas

from backend.app.services.conversation_service import (
    ConversationService,
    conversation_service,
)  # Import the existing conversation context builder

from backend.app.services.ollama_stream_service import (
    OllamaStreamService,
    OllamaStreamError,
    ollama_stream_service,
)  # Import the asynchronous Ollama streaming service

from backend.app.services.streaming_metrics_service import (
    StreamingMetricsService,
    streaming_metrics_service,
)  # Import the advanced research metrics processor


class ConversationStreamService:  # Define persistent multi-turn streaming functionality

    def __init__(
        self,
        repository: ConversationRepository,
        context_service: ConversationService,
        stream_service: OllamaStreamService,
        metrics_service: StreamingMetricsService,
    ):

        self.repository = repository  # Store the conversation repository

        self.context_service = context_service  # Store the existing context builder

        self.stream_service = stream_service  # Store the asynchronous inference service

        self.metrics_service = metrics_service  # Store the research metrics processor


    async def stream_message(
        self,
        conversation_id: str,
        request: ConversationMessageRequest,
    ) -> AsyncIterator[ConversationStreamEvent]:

        conversation = self.repository.get_conversation_detail(
            conversation_id
        )  # Retrieve the conversation and its complete stored history

        if conversation is None:  # Verify that the requested conversation exists

            raise LookupError("Conversation not found.")  # Reject an invalid conversation identifier

        messages = self.context_service.build_context(
            conversation,
            request.prompt,
        )  # Construct the LLM context using the existing context retention logic

        expected_updated_at = conversation["updated_at"]  # Preserve the original conversation revision timestamp

        model = conversation["model"]  # Retrieve the conversation's selected language model

        chunks: list[StreamChunkEvent] = []  # Preserve generated text chunks and timestamps

        completion: StreamCompletionEvent | None = None  # Initialize the final inference event

        yield ConversationStreamStartEvent(
            conversation_id=conversation_id,
            model=model,
            context_messages=len(messages),
        )  # Notify the caller that conversation streaming has started

        stream = self.stream_service.stream_chat(
            model=model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )  # Create the asynchronous LLM streaming generator

        async with aclosing(stream) as events:  # Ensure network resources are closed when streaming ends

            async for event in events:  # Process each generated streaming event

                if isinstance(event, StreamChunkEvent):  # Detect a generated text chunk

                    chunks.append(event)  # Preserve the text fragment and its arrival timestamp

                    yield event  # Immediately forward the generated text to the caller

                elif isinstance(event, StreamCompletionEvent):  # Detect successful model completion

                    completion = event  # Preserve the final inference information

                    break  # Stop consuming the completed inference stream

        if completion is None:  # Verify that a valid completion event was received

            raise OllamaStreamError(
                "Conversation streaming ended without completion."
            )  # Reject an incomplete conversation turn

        metrics = self.metrics_service.calculate(
            chunks=chunks,
            completion=completion,
        )  # Validate and normalize the streaming research metrics

        user_message = MessageCreate(
            role="user",
            content=request.prompt,
        )  # Prepare the user message for database persistence

        assistant_message = MessageCreate(
            role="assistant",
            content=completion.response,
            model=completion.model,
            latency_seconds=metrics.total_latency_seconds,
            generated_tokens=metrics.generated_tokens,
            tokens_per_second=metrics.tokens_per_second,
        )  # Prepare the assistant message and supported performance metrics

        saved = self.repository.save_turn(
            conversation_id=conversation_id,
            user_message=user_message,
            assistant_message=assistant_message,
            expected_updated_at=expected_updated_at,
        )  # Atomically store both messages and reject stale conversation revisions

        yield ConversationStreamCompletionEvent(
            conversation_id=conversation_id,
            model=completion.model,
            prompt=request.prompt,
            response=completion.response,
            context_messages=len(messages),
            user_message_id=saved["user_message_id"],
            assistant_message_id=saved["assistant_message_id"],
            metrics=metrics,
            persisted=True,
            success=True,
        )  # Return the final completion event only after successful database persistence


conversation_stream_service = ConversationStreamService(
    repository=conversation_repository,
    context_service=conversation_service,
    stream_service=ollama_stream_service,
    metrics_service=streaming_metrics_service,
)  # Create the reusable persistent conversation streaming service
