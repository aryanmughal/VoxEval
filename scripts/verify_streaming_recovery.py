
import asyncio  # Import asynchronous execution

import time  # Import performance measurement

from contextlib import aclosing  # Import asynchronous generator cleanup

from backend.app.core.streaming_policy import StreamingTimeoutPolicy  # Import configurable inference deadlines

from backend.app.core.streaming_exceptions import FirstTextTimeoutError  # Import the expected timeout exception

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
)  # Import structured streaming events

from backend.app.services.ollama_stream_service import OllamaStreamService  # Import the protected streaming service


MODEL = "qwen2.5:3b"  # Select the installed local language model

MESSAGES = [
    {
        "role": "user",
        "content": "Explain machine learning in one short sentence.",
    },
]  # Define a reproducible inference prompt


async def verify_recovery():  # Execute live timeout and recovery experiments

    print("\n===== VOXEVAL AI STREAMING RECOVERY =====")  # Display the experiment heading

    short_policy = StreamingTimeoutPolicy(
        first_text_timeout_seconds=0.001,
        idle_timeout_seconds=15,
        total_timeout_seconds=300,
    )  # Configure an intentionally restrictive first-text deadline

    short_service = OllamaStreamService(
        deadline_policy=short_policy
    )  # Create an isolated short-deadline service

    print("\nExperiment 1: Forced first-text timeout")  # Display the timeout experiment heading

    started = time.perf_counter()  # Record the experiment start time

    timeout_detected = False  # Initialize the timeout verification flag

    try:

        stream = short_service.stream_chat(
            model=MODEL,
            messages=MESSAGES,
            temperature=0.1,
            max_tokens=128,
        )  # Start real Ollama inference with a restrictive deadline

        async with aclosing(stream) as events:  # Ensure inference resources are closed

            async for event in events:

                print(event.event)  # Display any event received before the deadline

    except FirstTextTimeoutError as exc:

        timeout_detected = True  # Record the expected timeout

        print("Error code:", exc.code)  # Display the structured error code

        print(
            "Observed elapsed time:",
            round(time.perf_counter() - started, 4),
            "seconds",
        )  # Display observed timeout and cleanup duration

    assert timeout_detected, "Expected first-text timeout was not detected."  # Verify timeout enforcement

    print("[PASS] Live first-text timeout verified.")  # Confirm successful timeout detection

    print("\nExperiment 2: Recovery with normal deadlines\n")  # Display the recovery experiment heading

    normal_service = OllamaStreamService()  # Create a service using normal inference deadlines

    completion = None  # Initialize the successful completion record

    chunks = []  # Preserve generated response fragments

    stream = normal_service.stream_chat(
        model=MODEL,
        messages=MESSAGES,
        temperature=0.1,
        max_tokens=128,
    )  # Start a new inference request

    async with aclosing(stream) as events:  # Manage recovery stream resources

        async for event in events:

            if isinstance(event, StreamChunkEvent):  # Detect generated text

                chunks.append(event.content)  # Preserve the response fragment

                print(
                    event.content,
                    end="",
                    flush=True,
                )  # Display generated text progressively

            elif isinstance(event, StreamCompletionEvent):  # Detect successful inference completion

                completion = event  # Preserve the final inference result

    assert completion is not None  # Verify successful recovery completion

    assert "".join(chunks) == completion.response  # Verify response reconstruction

    print("\n\nRecovered model:", completion.model)  # Display the recovered model

    print(
        "First-text latency:",
        completion.ttft_approximation_seconds,
    )  # Display recovery responsiveness

    print(
        "Total latency:",
        completion.total_latency_seconds,
    )  # Display total recovery inference duration

    print("Received chunks:", completion.chunk_count)  # Display generated chunk count

    print("[PASS] Successful inference after timeout.")  # Confirm successful recovery

    print("\n[PASS] Live streaming timeout and recovery verified.")  # Confirm the complete experiment


if __name__ == "__main__":  # Execute only when the script is run directly

    asyncio.run(verify_recovery())  # Start the live recovery experiment
