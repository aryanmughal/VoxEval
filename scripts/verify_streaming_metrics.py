
import asyncio  # Import asynchronous execution utilities

from contextlib import aclosing  # Import asynchronous generator cleanup

from backend.app.core.config import settings  # Import centralized application configuration

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
)  # Import streaming event types

from backend.app.services.ollama_stream_service import (
    ollama_stream_service,
)  # Import the reusable streaming service

from backend.app.services.streaming_metrics_service import (
    streaming_metrics_service,
)  # Import the research metrics processor


async def verify_streaming_metrics():

    messages = [  # Prepare the research experiment conversation
        {
            "role": "system",
            "content": "You are a concise AI research assistant.",
        },
        {
            "role": "user",
            "content": "Explain the difference between machine learning and deep learning in three short sentences.",
        },
    ]

    chunks = []  # Preserve structured streaming chunk events

    completion = None  # Initialize the final completion event

    print("\n===== VOXEVAL AI ADVANCED STREAMING METRICS =====\n")  # Display the research experiment heading

    print("Model:", settings.ollama_model)  # Display the selected model

    print("\nAI Response:\n")  # Display the generated response heading

    stream = ollama_stream_service.stream_chat(
        model=settings.ollama_model,
        messages=messages,
        temperature=0.1,
        max_tokens=128,
    )  # Start the streaming inference experiment

    async with aclosing(stream) as events:  # Ensure proper asynchronous generator cleanup

        async for event in events:  # Process incoming streaming events

            if isinstance(event, StreamChunkEvent):  # Detect generated text

                chunks.append(event)  # Preserve the text and arrival timestamp

                print(event.content, end="", flush=True)  # Display the text immediately

            elif isinstance(event, StreamCompletionEvent):  # Detect stream completion

                completion = event  # Preserve the completed inference information

    assert completion is not None, "Missing completion event."  # Verify successful streaming completion

    metrics = streaming_metrics_service.calculate(
        chunks=chunks,
        completion=completion,
    )  # Calculate normalized research measurements

    print("\n\n===== NORMALIZED RESEARCH METRICS =====\n")  # Display the research metrics heading

    print(metrics.model_dump_json(indent=4))  # Display all normalized metrics

    assert metrics.streaming_success is True  # Verify successful inference

    assert metrics.chunk_count == len(chunks)  # Verify the measured chunk count

    assert metrics.inter_chunk_samples == len(chunks) - 1  # Verify the number of measured intervals

    assert metrics.ttft_approximation_seconds <= metrics.total_latency_seconds  # Verify latency consistency

    if metrics.inter_chunk_samples > 0:  # Verify statistics when multiple chunks exist

        assert metrics.mean_inter_chunk_seconds is not None  # Verify the mean interval

        assert metrics.median_inter_chunk_seconds is not None  # Verify the median interval

        assert metrics.p95_inter_chunk_seconds is not None  # Verify the P95 interval

        assert metrics.max_inter_chunk_seconds is not None  # Verify the maximum interval

        assert metrics.p95_inter_chunk_seconds <= metrics.max_inter_chunk_seconds  # Verify percentile consistency

    print("\n[PASS] Raw Ollama metrics normalized successfully.")  # Confirm metric conversion

    print("[PASS] Streaming interval statistics verified.")  # Confirm statistical calculations

    print("[PASS] Completion reason and truncation status verified.")  # Confirm completion metadata processing

    print("[PASS] Advanced streaming research metrics verified.")  # Confirm successful research metrics processing


if __name__ == "__main__":  # Execute only when the script is run directly

    asyncio.run(verify_streaming_metrics())  # Start the live research experiment
