
import asyncio  # Import asynchronous execution utilities

from contextlib import aclosing  # Import asynchronous generator cleanup

from backend.app.core.config import settings  # Import centralized model configuration

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
)  # Import streaming event types

from backend.app.services.ollama_stream_service import (
    ollama_stream_service,
)  # Import the reusable streaming service


async def verify_stream_service():

    messages = [  # Prepare the conversation context

        {
            "role": "system",
            "content": "You are a concise AI research assistant.",
        },

        {
            "role": "user",
            "content": "Explain the difference between machine learning and deep learning in three short sentences.",
        },

    ]

    chunks = []  # Preserve the received text fragments

    completion = None  # Initialize the final completion event

    print("\n===== VOXEVAL AI STREAMING SERVICE =====\n")  # Display the verification heading

    print("Model:", settings.ollama_model)  # Display the configured language model

    print("\nAI Response:\n")  # Display the generated response heading

    stream = ollama_stream_service.stream_chat(
        model=settings.ollama_model,
        messages=messages,
        temperature=0.1,
        max_tokens=128,
    )  # Create the asynchronous streaming generator

    async with aclosing(stream) as events:  # Ensure the generator is closed when processing ends

        async for event in events:  # Consume the generated streaming events

            if isinstance(event, StreamChunkEvent):  # Detect a generated text chunk

                chunks.append(event.content)  # Preserve the received text fragment

                assert event.chunk_index == len(chunks)  # Verify sequential chunk numbering

                print(event.content, end="", flush=True)  # Display the text immediately

            elif isinstance(event, StreamCompletionEvent):  # Detect successful stream completion

                completion = event  # Preserve the final completion event

    assert completion is not None, "Completion event was not received."  # Verify successful completion

    assert completion.response == "".join(chunks)  # Verify accurate response reconstruction

    assert completion.chunk_count == len(chunks)  # Verify the reported chunk count

    assert (
        0 <= completion.ttft_approximation_seconds
        <= completion.total_latency_seconds
    )  # Verify timing consistency

    print("\n\n===== STREAM COMPLETION EVENT =====\n")  # Display the completion heading

    print(completion.model_dump_json(indent=4))  # Display the structured completion event

    print("\n[PASS] Streaming chunk sequence verified.")  # Confirm sequential chunk delivery

    print("[PASS] Complete response reconstruction verified.")  # Confirm response reconstruction

    print("[PASS] Streaming timing consistency verified.")  # Confirm timing consistency

    print("[PASS] Reusable asynchronous streaming service verified.")  # Confirm successful service verification


if __name__ == "__main__":  # Execute the verification when run directly

    asyncio.run(verify_stream_service())  # Start the asynchronous verification experiment
