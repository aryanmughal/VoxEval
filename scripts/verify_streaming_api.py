
import json  # Import JSON decoding utilities

import time  # Import high-resolution performance measurement

import httpx  # Import the HTTP client


BASE_URL = "http://127.0.0.1:8000/api/v1"  # Define the local REST API address


def consume_stream(client, endpoint, payload):  # Consume and verify a complete SSE response

    fragments = []  # Preserve received text fragments

    completion = None  # Initialize the final completion event

    event_name = None  # Initialize the current SSE event name

    data_lines = []  # Preserve the current SSE data lines

    first_text_latency = None  # Initialize HTTP client first-text latency

    started = False  # Track receipt of the start event

    start_time = time.perf_counter()  # Record the HTTP request start time

    with client.stream("POST", endpoint, json=payload) as response:  # Open the streaming HTTP request

        response.raise_for_status()  # Verify the HTTP response status

        assert response.headers["content-type"].startswith("text/event-stream")  # Verify the SSE content type

        for line in response.iter_lines():  # Read incoming HTTP response lines progressively

            if line.startswith("event:"):  # Detect an SSE event name

                event_name = line[6:].strip()  # Extract the event name

            elif line.startswith("data:"):  # Detect SSE event data

                data_lines.append(line[5:].lstrip(" "))  # Preserve the JSON data

            elif line == "" and data_lines:  # Detect the end of an SSE event

                event = json.loads("\n".join(data_lines))  # Decode the complete JSON payload

                assert event["event"] == event_name  # Verify event-name consistency

                if event_name == "start":  # Detect the stream start event

                    assert not started  # Reject duplicate start events

                    started = True  # Record successful stream initialization

                elif event_name == "chunk":  # Detect generated text

                    assert started and completion is None  # Verify the expected event lifecycle

                    if first_text_latency is None:  # Detect the first generated text fragment

                        first_text_latency = time.perf_counter() - start_time  # Measure HTTP client first-text latency

                    fragments.append(event["content"])  # Preserve the received text fragment

                    print(event["content"], end="", flush=True)  # Display the text progressively

                elif event_name == "done":  # Detect successful streaming completion

                    assert started and completion is None  # Verify that completion occurs only once

                    completion = event  # Preserve the complete response

                elif event_name == "error":  # Detect an application-level streaming error

                    raise RuntimeError(event)  # Reject the failed streaming request

                event_name = None  # Reset the current event name

                data_lines = []  # Reset the current event data

    total_latency = time.perf_counter() - start_time  # Measure total HTTP client latency

    assert completion is not None, "Missing completion event."  # Verify successful completion

    assert completion["success"] is True  # Verify the application success status

    assert completion["response"] == "".join(fragments)  # Verify response reconstruction

    assert first_text_latency is not None  # Verify that text fragments were received

    print("\n\nHTTP client first-text latency:", round(first_text_latency, 4))  # Display client-side responsiveness

    print("HTTP client total latency:", round(total_latency, 4))  # Display complete HTTP latency

    print("Server research metrics:")  # Display the server measurement heading

    print(json.dumps(completion["metrics"], indent=4))  # Display normalized research metrics

    return completion  # Return the completed streaming response


def verify_streaming_api():  # Execute stateless and persistent streaming experiments

    with httpx.Client(timeout=330.0) as client:  # Create a reusable local HTTP client

        print("\n===== STATELESS STREAMING API =====\n")  # Display the first experiment heading

        result = consume_stream(  # Execute the stateless streaming experiment
            client,
            f"{BASE_URL}/chat/stream",
            {
                "prompt": "Explain artificial intelligence in two short sentences.",
                "temperature": 0.1,
                "max_tokens": 128,
            },
        )

        assert result["persisted"] is False  # Verify stateless operation

        print("\n[PASS] Stateless streaming API verified.")  # Confirm successful stateless streaming

        response = client.post(  # Create an isolated experimental conversation
            f"{BASE_URL}/conversations",
            json={
                "title": "Temporary Streaming API Experiment",
                "system_prompt": "You are a concise research assistant.",
            },
        )

        response.raise_for_status()  # Verify conversation creation

        conversation_id = response.json()["id"]  # Preserve the temporary conversation identifier

        try:

            prompts = [  # Define the contextual streaming experiment
                "My research project is called VoxEval AI. Reply briefly.",
                "It evaluates speech conversational AI using large language models. Reply briefly.",
                "What is my research project called and what does it evaluate?",
            ]

            results = []  # Preserve completed persistent streaming turns

            for index, prompt in enumerate(prompts, start=1):  # Execute each conversation turn

                print(f"\n===== PERSISTENT STREAMING TURN {index} =====\n")  # Display the current experiment heading

                result = consume_stream(  # Execute a persistent streaming HTTP request
                    client,
                    f"{BASE_URL}/conversations/{conversation_id}/messages/stream",
                    {
                        "prompt": prompt,
                        "temperature": 0.1,
                        "max_tokens": 128,
                    },
                )

                assert result["persisted"] is True  # Verify successful database persistence

                assert result["context_messages"] == index * 2  # Verify progressive context retention

                results.append(result)  # Preserve the completed conversation turn

            history_response = client.get(f"{BASE_URL}/conversations/{conversation_id}/messages")  # Retrieve persistent history

            history_response.raise_for_status()  # Verify successful history retrieval

            history = history_response.json()  # Decode the stored conversation history

            assert history["count"] == 6  # Verify that three complete turns were stored

            for index, result in enumerate(results):  # Verify persisted message identifiers

                assert history["messages"][index * 2]["id"] == result["user_message_id"]  # Verify the stored user message

                assert history["messages"][index * 2 + 1]["id"] == result["assistant_message_id"]  # Verify the stored assistant message

            print("\nCompleted turns:", len(results))  # Display the number of completed turns

            print("Stored messages:", history["count"])  # Display the persisted message count

            print("Context progression:", [item["context_messages"] for item in results])  # Display context growth

            final_response = results[-1]["response"].lower()  # Normalize the final response

            recall = "voxeval ai" in final_response and "speech" in final_response and ("large language model" in final_response or "llm" in final_response)  # Perform preliminary context recall evaluation

            print("Context recall heuristic:", "PASS" if recall else "REVIEW")  # Display the preliminary recall result

            print("[PASS] Persistent streaming REST API verified.")  # Confirm successful persistent streaming

        finally:

            cleanup = client.delete(f"{BASE_URL}/conversations/{conversation_id}")  # Delete only the temporary experimental conversation

            cleanup.raise_for_status()  # Verify successful experiment cleanup

            assert cleanup.status_code == 204  # Verify the expected deletion status

            print("[PASS] Temporary API experiment cleaned up.")  # Confirm successful cleanup

        print("\n[PASS] VoxEval AI streaming REST APIs verified.")  # Confirm successful HTTP streaming verification


if __name__ == "__main__":  # Execute only when the script is run directly

    verify_streaming_api()  # Start the live streaming API experiments
