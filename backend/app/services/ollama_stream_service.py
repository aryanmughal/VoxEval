from contextlib import aclosing  # Import asynchronous generator cleanup

from backend.app.core.streaming_policy import StreamingTimeoutPolicy, streaming_timeout_policy  # Import configurable streaming deadlines

from backend.app.services.streaming_deadline_service import StreamingDeadlineController  # Import the asynchronous deadline controller
import json  # Import JSON parsing utilities

import time  # Import high-resolution performance timing

from collections.abc import AsyncIterator  # Import asynchronous iterator typing

import httpx  # Import the asynchronous HTTP client

from backend.app.core.config import settings  # Import centralized application configuration

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
    StreamEvent,
)  # Import structured streaming event schemas


class OllamaStreamError(RuntimeError):  # Define a dedicated streaming inference exception

    pass  # Inherit standard runtime exception behaviour


class OllamaStreamService:  # Define the reusable asynchronous streaming service

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float | None = None,
        deadline_policy: StreamingTimeoutPolicy | None = None,
    ):

        self.base_url = (
            base_url or settings.ollama_base_url
        ).rstrip("/")  # Configure the Ollama server URL

        self.timeout = (
            timeout if timeout is not None else settings.ollama_timeout
        )  # Configure the HTTP transport timeout

        self.deadline_policy = (
            deadline_policy
            if deadline_policy is not None
            else streaming_timeout_policy
        )  # Configure application-level inference deadlines

    async def stream_chat(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 256,
        num_ctx: int | None = None,  # Allow callers to configure context capacity
    ) -> AsyncIterator[StreamEvent]:

        controller = StreamingDeadlineController(
            self.deadline_policy
        )  # Create independent deadlines for this inference request

        stream = self._stream_chat_uncontrolled(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            num_ctx=num_ctx,  # Forward the requested context capacity
        )  # Create the original native Ollama streaming generator

        async with aclosing(stream) as events:  # Guarantee upstream generator cleanup

            while True:  # Consume inference events until completion

                try:

                    event = await controller.next_event(
                        events
                    )  # Retrieve the next event within the active deadline

                except StopAsyncIteration:

                    break  # Stop when the upstream generator finishes

                remaining, error_class = controller.remaining_budget()  # Check the deadline after receiving the event

                if remaining <= 0:  # Detect an expired inference deadline

                    raise error_class(
                        "Streaming deadline exceeded."
                    )  # Reject events received after the deadline

                if isinstance(event, StreamChunkEvent):  # Detect generated text

                    if event.content:  # Verify that actual text was received

                        controller.mark_text_received()  # Reset the idle timeout clock

                yield event  # Forward the validated event to the caller

                if isinstance(event, StreamCompletionEvent):  # Detect successful completion

                    return  # Finish the protected inference stream

    async def _stream_chat_uncontrolled(  # Preserve the existing native Ollama streaming implementation
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 256,
        num_ctx: int | None = None,  # Allow an explicit model context capacity
    ) -> AsyncIterator[StreamEvent]:

        payload = {  # Construct the native Ollama streaming request

            "model": model,  # Select the language model

            "messages": messages,  # Supply the conversation context

            "stream": True,  # Enable progressive text generation

            "options": {

                "temperature": temperature,  # Configure generation randomness

                "num_predict": max_tokens,  # Configure the output token limit

            },

        }
        if num_ctx is not None:

            if type(num_ctx) is not int or num_ctx <= 0:
                raise ValueError("Invalid context window.")  # Reject invalid context capacities

            payload["options"]["num_ctx"] = num_ctx  # Explicitly configure the Ollama context window
        chunks: list[str] = []  # Preserve received text fragments

        first_text_time: float | None = None  # Initialize first-text timing

        final_data: dict | None = None  # Initialize the final completion record

        start_time = time.perf_counter()  # Record the inference start time

        try:  # Handle streaming connection and protocol errors

            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:  # Open an asynchronous HTTP client

                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/chat",
                    json=payload,
                ) as response:  # Establish the streaming HTTP connection

                    response.raise_for_status()  # Reject unsuccessful HTTP responses

                    async for line in response.aiter_lines():  # Process each NDJSON record progressively

                        if not line.strip():  # Detect empty response lines

                            continue  # Skip empty lines

                        try:  # Attempt to decode the incoming JSON record

                            data = json.loads(line)  # Convert JSON text into Python data

                        except json.JSONDecodeError as exc:  # Handle malformed streaming records

                            raise OllamaStreamError(
                                "Ollama returned invalid streaming JSON."
                            ) from exc  # Report the malformed JSON error

                        if not isinstance(data, dict):  # Verify the expected JSON object structure

                            raise OllamaStreamError(
                                "Invalid Ollama streaming record."
                            )  # Reject unsupported response structures

                        if data.get("error"):  # Detect upstream inference errors

                            raise OllamaStreamError(
                                str(data["error"])
                            )  # Report the Ollama error

                        message = data.get("message", {})  # Extract the generated message object

                        if not isinstance(message, dict):  # Validate the message structure

                            raise OllamaStreamError(
                                "Invalid Ollama streaming message."
                            )  # Reject malformed message objects

                        content = message.get("content", "")  # Extract the generated text fragment

                        if not isinstance(content, str):  # Verify the text content type

                            raise OllamaStreamError(
                                "Invalid streaming content type."
                            )  # Reject non-text content

                        if content:  # Process non-empty generated text

                            current_time = time.perf_counter()  # Record the chunk arrival time

                            if first_text_time is None:  # Detect the first generated text

                                first_text_time = current_time  # Preserve the first-text timestamp

                            chunks.append(content)  # Store the received text fragment

                            yield StreamChunkEvent(
                                content=content,
                                chunk_index=len(chunks),
                                elapsed_seconds=round(
                                    current_time - start_time, 4
                                ),
                            )  # Deliver the text chunk immediately to the caller

                        if data.get("done") is True:  # Detect the terminal completion record

                            final_data = data  # Preserve the final inference information

                            break  # Stop processing the completed stream

        except httpx.TimeoutException as exc:  # Handle HTTP connection or read timeouts

            raise OllamaStreamError(
                "Ollama streaming inference timed out."
            ) from exc  # Return a consistent timeout exception

        except httpx.HTTPStatusError as exc:  # Handle unsuccessful HTTP status codes

            raise OllamaStreamError(
                f"Ollama returned HTTP {exc.response.status_code}."
            ) from exc  # Report the upstream HTTP failure

        except httpx.RequestError as exc:  # Handle connection and transport failures

            raise OllamaStreamError(
                "Unable to connect to Ollama streaming service."
            ) from exc  # Report the streaming connection failure

        end_time = time.perf_counter()  # Record the completed streaming duration

        if final_data is None:  # Verify that a terminal completion record was received

            raise OllamaStreamError(
                "Streaming ended without a completion record."
            )  # Reject interrupted or incomplete responses

        if first_text_time is None:  # Verify that generated text was received

            raise OllamaStreamError(
                "Ollama returned no generated text."
            )  # Reject an empty streaming response

        complete_response = "".join(chunks)  # Reconstruct the complete generated response

        if not complete_response.strip():  # Reject responses containing only whitespace

            raise OllamaStreamError(
                "Ollama returned an empty response."
            )  # Report the empty response

        raw_metrics = {  # Preserve original inference metrics for research processing

            key: final_data.get(key)

            for key in (

                "total_duration",

                "load_duration",

                "prompt_eval_count",

                "prompt_eval_duration",

                "eval_count",

                "eval_duration",

            )

        }

        yield StreamCompletionEvent(
            model=final_data.get("model") or model,
            response=complete_response,
            chunk_count=len(chunks),
            ttft_approximation_seconds=round(
                first_text_time - start_time, 4
            ),
            total_latency_seconds=round(
                end_time - start_time, 4
            ),
            completion_reason=final_data.get("done_reason") or "unknown",
            raw_metrics=raw_metrics,
        )  # Deliver the completed response and original research metrics


ollama_stream_service = OllamaStreamService()  # Create the reusable streaming service instance
