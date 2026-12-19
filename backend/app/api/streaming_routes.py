
import asyncio  # Import asynchronous cancellation support
import logging  # Import application logging

from contextlib import aclosing  # Import asynchronous generator cleanup

from fastapi import APIRouter, HTTPException  # Import REST routing and HTTP exceptions
from fastapi.responses import StreamingResponse  # Import HTTP streaming response support

from backend.app.core.config import settings  # Import centralized application settings
from backend.app.core.streaming_exceptions import StreamingDeadlineError  # Import structured deadline exceptions

from backend.app.schemas.chat import ChatRequest  # Import stateless chat request schema
from backend.app.schemas.conversation import ConversationMessageRequest  # Import conversation message validation
from backend.app.schemas.streaming import StreamChunkEvent, StreamCompletionEvent  # Import structured streaming events

from backend.app.repositories.conversation_repository import conversation_repository  # Import persistent conversation access

from backend.app.services.ollama_stream_service import ollama_stream_service, OllamaStreamError  # Import streaming inference
from backend.app.services.streaming_metrics_service import streaming_metrics_service  # Import research metrics calculation
from backend.app.services.conversation_stream_service import conversation_stream_service  # Import persistent streaming

from backend.app.utils.sse import encode_sse  # Import the SSE event encoder


logger = logging.getLogger(__name__)  # Create the streaming router logger

router = APIRouter(prefix="/api/v1", tags=["Streaming"])  # Create the streaming REST router


STREAM_HEADERS = {  # Define HTTP headers for progressive response delivery
    "Cache-Control": "no-cache, no-transform",
    "X-Accel-Buffering": "no",
}


# ============================================================
# STRUCTURED STREAMING ERROR
# ============================================================

def error_event(code: str, message: str) -> str:  # Construct a structured streaming error

    return encode_sse("error", {  # Encode an application-level error event
        "event": "error",
        "code": code,
        "message": message,
        "success": False,
    })


# ============================================================
# STATELESS STREAMING ENDPOINT
# ============================================================

@router.post("/chat/stream", response_class=StreamingResponse)  # Register the stateless streaming endpoint
async def stream_chat(request: ChatRequest):

    prompt = request.prompt.strip()  # Remove surrounding whitespace

    if not prompt:  # Reject whitespace-only prompts

        raise HTTPException(
            status_code=422,
            detail="Prompt cannot be blank.",
        )  # Return a validation error

    model = request.model or settings.ollama_model  # Select the requested or default language model

    async def generate():  # Define the asynchronous SSE response generator

        chunks = []  # Preserve received streaming chunks

        completion = None  # Initialize the final inference event

        messages = [  # Construct a stateless LLM conversation
            {
                "role": "system",
                "content": "You are a helpful and accurate AI assistant.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ]

        try:

            yield encode_sse("start", {  # Notify the client that inference is starting
                "event": "start",
                "model": model,
                "context_messages": len(messages),
                "persistent": False,
            })

            stream = ollama_stream_service.stream_chat(  # Create the asynchronous inference stream
                model=model,
                messages=messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )

            async with aclosing(stream) as events:  # Ensure upstream streaming resources are closed

                async for event in events:  # Process each generated event

                    if isinstance(event, StreamChunkEvent):  # Detect a generated text fragment

                        chunks.append(event)  # Preserve the chunk for research metrics

                        yield encode_sse(
                            "chunk",
                            event,
                        )  # Forward the chunk immediately

                    elif isinstance(event, StreamCompletionEvent):  # Detect model completion

                        completion = event  # Preserve the completed inference result

                        break  # Stop consuming the completed upstream stream

            if completion is None:  # Verify successful inference completion

                raise OllamaStreamError(
                    "Stream ended without completion."
                )  # Reject incomplete inference

            metrics = streaming_metrics_service.calculate(
                chunks,
                completion,
            )  # Calculate validated research metrics

            yield encode_sse("done", {  # Deliver the complete stateless response
                "event": "done",
                "model": completion.model,
                "response": completion.response,
                "metrics": metrics.model_dump(mode="json"),
                "persisted": False,
                "success": True,
            })

        # ----------------------------------------------------
        # STATELESS EXCEPTION HANDLING
        # ----------------------------------------------------

        except asyncio.CancelledError:  # Detect asynchronous request cancellation

            raise  # Preserve cancellation and allow resource cleanup

        except StreamingDeadlineError as exc:  # Handle specific inference deadline exceptions

            logger.warning(
                "Stateless streaming deadline exceeded: %s",
                exc.code,
            )  # Record the stateless timeout category

            yield error_event(
                exc.code,
                str(exc),
            )  # Return the correct structured timeout event

        except OllamaStreamError:  # Handle upstream inference failure

            logger.exception(
                "Stateless streaming inference failed."
            )  # Record diagnostic details

            yield error_event(
                "inference_failed",
                "Streaming inference failed.",
            )  # Notify the client safely

        except ValueError:  # Handle invalid research metrics

            logger.exception(
                "Stateless streaming metrics validation failed."
            )  # Record diagnostic details

            yield error_event(
                "invalid_metrics",
                "Streaming metrics validation failed.",
            )  # Return a structured metrics error

        except Exception:  # Handle unexpected streaming failures

            logger.exception(
                "Unexpected stateless streaming failure."
            )  # Record the internal exception

            yield error_event(
                "internal_error",
                "An unexpected streaming error occurred.",
            )  # Avoid exposing internal details

    return StreamingResponse(  # Return the asynchronous HTTP response
        generate(),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )


# ============================================================
# PERSISTENT MULTI-TURN STREAMING ENDPOINT
# ============================================================

@router.post(
    "/conversations/{conversation_id}/messages/stream",
    response_class=StreamingResponse,
)  # Register persistent streaming
async def stream_conversation(
    conversation_id: str,
    request: ConversationMessageRequest,
):

    conversation = conversation_repository.get_conversation(
        conversation_id
    )  # Check conversation existence before sending headers

    if conversation is None:  # Detect a missing conversation

        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )  # Return a conventional HTTP error

    async def generate():  # Define the persistent SSE response generator

        try:

            stream = conversation_stream_service.stream_message(  # Start persistent multi-turn streaming
                conversation_id=conversation_id,
                request=request,
            )

            async with aclosing(stream) as events:  # Ensure the persistent generator is closed correctly

                async for event in events:  # Consume structured conversation streaming events

                    yield encode_sse(
                        event.event,
                        event,
                    )  # Forward start, chunk and completion events

        # ----------------------------------------------------
        # PERSISTENT EXCEPTION HANDLING
        # ----------------------------------------------------

        except asyncio.CancelledError:  # Detect request cancellation

            raise  # Preserve cancellation semantics

        except StreamingDeadlineError as exc:  # Handle specific inference deadline exceptions before RuntimeError

            logger.warning(
                "Persistent streaming deadline exceeded: %s",
                exc.code,
            )  # Record the persistent timeout category

            yield error_event(
                exc.code,
                str(exc),
            )  # Return the correct structured timeout event

        except LookupError:  # Detect conversation deletion during inference

            yield error_event(
                "conversation_not_found",
                "Conversation no longer exists.",
            )  # Notify the streaming client

        except OllamaStreamError:  # Detect upstream inference failure

            logger.exception(
                "Persistent streaming inference failed."
            )  # Record diagnostic details

            yield error_event(
                "inference_failed",
                "Streaming inference failed.",
            )  # Return a structured inference error

        except ValueError:  # Detect invalid completion metrics

            logger.exception(
                "Persistent streaming metrics validation failed."
            )  # Record diagnostic details

            yield error_event(
                "invalid_metrics",
                "Streaming metrics validation failed.",
            )  # Return a structured metrics error

        except RuntimeError as exc:  # Detect conversation conflicts or other runtime errors

            if "changed during inference" in str(exc):  # Identify the existing repository conflict error

                yield error_event(
                    "conversation_conflict",
                    "Conversation changed during inference. Please retry.",
                )  # Report stale context

            else:

                logger.exception(
                    "Persistent streaming runtime failure."
                )  # Record unexpected runtime details

                yield error_event(
                    "internal_error",
                    "An unexpected streaming error occurred.",
                )  # Return a safe error message

        except Exception:  # Handle unexpected persistence or streaming failures

            logger.exception(
                "Unexpected persistent streaming failure."
            )  # Record internal diagnostic details

            yield error_event(
                "internal_error",
                "An unexpected streaming error occurred.",
            )  # Notify the client safely

    return StreamingResponse(  # Return the persistent asynchronous HTTP response
        generate(),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )
