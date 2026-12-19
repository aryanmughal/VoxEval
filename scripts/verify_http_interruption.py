
import asyncio  # Import asynchronous execution

import json  # Import JSON event decoding

import time  # Import performance measurement

from uuid import uuid4  # Import unique experiment identifiers

from collections.abc import AsyncIterator  # Import asynchronous iterator typing

from contextlib import aclosing  # Import asynchronous generator cleanup

import httpx  # Import the asynchronous HTTP client


BASE_URL = "http://127.0.0.1:8157"  # Define the local FastAPI server

MODEL = "qwen2.5:3b"  # Select the installed local language model

SETTLE_SECONDS = 3.0  # Allow time for server-side disconnection processing

LONG_PROMPT = (
    "Write a detailed tutorial about machine learning, "
    "including at least 20 examples and detailed explanations. "
    "Continue until you reach the maximum response length."
)  # Encourage prolonged text generation for interruption testing


async def read_events(response: httpx.Response) -> AsyncIterator[dict]:  # Decode incoming SSE events

    async for line in response.aiter_lines():  # Read progressive HTTP response lines

        if line.startswith("data: "):  # Identify serialized SSE event data

            yield json.loads(line[6:])  # Decode the JSON event payload


async def interrupt_stream(
    client: httpx.AsyncClient,
    endpoint: str,
    payload: dict,
) -> dict:  # Interrupt an active HTTP streaming request

    started = time.perf_counter()  # Record the request start time

    first_chunk = None  # Initialize the first received text fragment

    first_text_latency = None  # Initialize the first-text latency measurement

    async with client.stream(
        "POST",
        endpoint,
        json=payload,
    ) as response:  # Open a real streaming HTTP connection

        response.raise_for_status()  # Reject unsuccessful HTTP responses

        assert "text/event-stream" in response.headers.get(
            "content-type", ""
        )  # Verify the streaming response format

        async with aclosing(read_events(response)) as events:  # Manage the SSE event reader

            async for event in events:  # Consume progressive streaming events

                event_type = event.get("event")  # Identify the event category

                if event_type == "error":  # Detect unexpected inference errors

                    raise RuntimeError(str(event))  # Reject an unsuccessful experiment

                if event_type == "done":  # Detect premature completion

                    raise RuntimeError(
                        "Inference completed before interruption."
                    )  # Reject an invalid interruption experiment

                if event_type == "chunk" and event.get("content"):  # Detect the first generated text

                    first_chunk = event["content"]  # Preserve the received text

                    first_text_latency = time.perf_counter() - started  # Measure HTTP first-text latency

                    print("First text received:", repr(first_chunk))  # Display the first text fragment

                    print("Interrupting HTTP connection...")  # Announce the deliberate interruption

                    break  # Stop consuming the active response

    closed_at = time.perf_counter()  # Record completion of client-side connection cleanup

    assert first_chunk is not None  # Verify that actual generation started

    return {
        "first_chunk": first_chunk,
        "first_text_latency_seconds": round(first_text_latency, 4),
        "client_close_duration_seconds": round(
            closed_at - started - first_text_latency, 4
        ),
        "client_connection_closed": response.is_closed,
    }  # Return the interruption experiment measurements


async def get_message_count(
    client: httpx.AsyncClient,
    conversation_id: str,
) -> int:  # Inspect the stored conversation history

    response = await client.get(
        f"/api/v1/conversations/{conversation_id}/messages"
    )  # Retrieve persistent conversation messages

    response.raise_for_status()  # Verify successful database retrieval

    messages = response.json()["messages"]  # Extract stored messages

    return len(messages)  # Return the number of persisted messages


async def verify_recovery(
    client: httpx.AsyncClient,
    conversation_id: str,
) -> dict:  # Verify successful inference after interruption

    chunks = []  # Preserve generated response fragments

    completion = None  # Initialize the completion event

    started = time.perf_counter()  # Record the recovery request start time

    async with client.stream(
        "POST",
        f"/api/v1/conversations/{conversation_id}/messages/stream",
        json={
            "prompt": "Explain artificial intelligence in one short sentence.",
            "temperature": 0.1,
            "max_tokens": 128,
        },
    ) as response:  # Start a new persistent streaming request

        response.raise_for_status()  # Verify successful HTTP response headers

        async with aclosing(read_events(response)) as events:  # Manage the SSE reader

            async for event in events:  # Process recovery inference events

                event_type = event.get("event")  # Identify the event type

                if event_type == "error":  # Detect recovery failure

                    raise RuntimeError(str(event))  # Reject unsuccessful recovery

                if event_type == "chunk":  # Detect generated text

                    chunks.append(event["content"])  # Preserve the response fragment

                    print(
                        event["content"],
                        end="",
                        flush=True,
                    )  # Display the generated response progressively

                elif event_type == "done":  # Detect successful completion

                    completion = event  # Preserve the final response

                    break  # Stop reading after successful completion

    elapsed = time.perf_counter() - started  # Calculate total recovery duration

    assert completion is not None  # Verify that recovery completed successfully

    assert completion["success"] is True  # Verify application-level success

    assert completion["persisted"] is True  # Verify successful conversation storage

    assert "".join(chunks) == completion["response"]  # Verify response reconstruction

    print("\n")  # Separate generated text from verification results

    return {
        "response": completion["response"],
        "recovery_latency_seconds": round(elapsed, 4),
        "chunk_count": len(chunks),
        "persisted": completion["persisted"],
        "success": completion["success"],
    }  # Return the successful recovery measurements


async def verify_http_interruption():  # Execute the complete live interruption experiment

    print("\n===== VOXEVAL AI HTTP INTERRUPTION =====")  # Display the experiment heading

    conversation_id = None  # Initialize the temporary conversation identifier

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=330.0,
    ) as client:  # Create the real asynchronous HTTP client

        health = await client.get("/health")  # Verify initial backend health

        health.raise_for_status()  # Reject an unavailable backend

        print("[PASS] Initial backend health verified.")  # Confirm backend availability

        try:

            # ==================================================
            # EXPERIMENT 1: STATELESS HTTP INTERRUPTION
            # ==================================================

            print("\nExperiment 1: Stateless interruption")  # Display the experiment heading

            stateless_result = await interrupt_stream(
                client,
                "/api/v1/chat/stream",
                {
                    "prompt": LONG_PROMPT,
                    "model": MODEL,
                    "temperature": 0.1,
                    "max_tokens": 1024,
                },
            )  # Interrupt a real stateless inference request

            print(
                json.dumps(stateless_result, indent=4)
            )  # Display stateless interruption measurements

            assert stateless_result["client_connection_closed"]  # Verify client-side connection closure

            await asyncio.sleep(SETTLE_SECONDS)  # Allow disconnection processing

            print("[PASS] Stateless HTTP connection closed.")  # Confirm client-side interruption

            # ==================================================
            # EXPERIMENT 2: CREATE TEMPORARY CONVERSATION
            # ==================================================

            print("\nExperiment 2: Create temporary conversation")  # Display the experiment heading

            response = await client.post(
                "/api/v1/conversations",
                json={
                    "title": f"HTTP Interruption Test {uuid4()}",
                    "model": MODEL,
                    "system_prompt": "You are a helpful research assistant.",
                },
            )  # Create an isolated experiment conversation

            response.raise_for_status()  # Verify successful conversation creation

            conversation_id = response.json()["id"]  # Preserve the temporary conversation identifier

            print("Conversation ID:", conversation_id)  # Display the experiment identifier

            initial_count = await get_message_count(
                client,
                conversation_id,
            )  # Inspect initial conversation history

            assert initial_count == 0  # Verify that the experiment starts with no messages

            print("[PASS] Temporary conversation created.")  # Confirm experiment isolation

            # ==================================================
            # EXPERIMENT 3: PERSISTENT HTTP INTERRUPTION
            # ==================================================

            print("\nExperiment 3: Persistent interruption")  # Display the experiment heading

            persistent_result = await interrupt_stream(
                client,
                f"/api/v1/conversations/{conversation_id}/messages/stream",
                {
                    "prompt": LONG_PROMPT,
                    "temperature": 0.1,
                    "max_tokens": 1024,
                },
            )  # Interrupt persistent multi-turn inference

            print(
                json.dumps(persistent_result, indent=4)
            )  # Display persistent interruption measurements

            assert persistent_result["client_connection_closed"]  # Verify client-side connection closure

            await asyncio.sleep(SETTLE_SECONDS)  # Allow server-side cancellation processing

            interrupted_count = await get_message_count(
                client,
                conversation_id,
            )  # Inspect conversation history after interruption

            print(
                "Messages after interruption:",
                interrupted_count,
            )  # Display the number of stored messages

            assert interrupted_count == initial_count, (
                "Unexpected messages were stored after interruption."
            )  # Verify that the interrupted turn was not persisted

            print("[PASS] No interrupted conversation turn stored.")  # Confirm database protection

            # ==================================================
            # EXPERIMENT 4: SUCCESSFUL RECOVERY
            # ==================================================

            print("\nExperiment 4: Recovery after interruption\n")  # Display the recovery experiment heading

            recovery_result = await verify_recovery(
                client,
                conversation_id,
            )  # Execute a valid inference request after interruption

            print(
                json.dumps(recovery_result, indent=4)
            )  # Display recovery performance measurements

            final_count = await get_message_count(
                client,
                conversation_id,
            )  # Inspect the recovered conversation history

            print("Messages after recovery:", final_count)  # Display the final stored message count

            assert final_count == initial_count + 2  # Verify exactly one successful conversation turn

            print("[PASS] Successful recovery after interruption.")  # Confirm recovery functionality

            print("[PASS] Exactly two completed messages stored.")  # Confirm atomic persistence

            # ==================================================
            # EXPERIMENT 5: FINAL BACKEND HEALTH
            # ==================================================

            health = await client.get("/health")  # Verify backend availability after interruption

            health.raise_for_status()  # Reject backend health failures

            print("[PASS] Final backend health verified.")  # Confirm continued backend operation

        finally:

            if conversation_id is not None:  # Detect an existing temporary experiment

                response = await client.delete(
                    f"/api/v1/conversations/{conversation_id}"
                )  # Delete only the temporary experiment conversation

                response.raise_for_status()  # Verify successful cleanup

                verification = await client.get(
                    f"/api/v1/conversations/{conversation_id}"
                )  # Confirm that the experiment conversation was removed

                assert verification.status_code == 404  # Verify successful experiment deletion

                print("[PASS] Temporary experiment cleaned up.")  # Confirm database cleanup

    print("\n[PASS] HTTP interruption and recovery verified.")  # Confirm complete experiment success


if __name__ == "__main__":  # Execute only when the script is run directly

    asyncio.run(verify_http_interruption())  # Start the live HTTP interruption experiment
