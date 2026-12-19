
import asyncio  # Import asynchronous execution utilities
import json  # Import JSON parsing utilities
import time  # Import high-resolution performance timing
import httpx  # Import the asynchronous HTTP client


async def verify_streaming():

    url = "http://127.0.0.1:11434/api/chat"  # Define the native Ollama chat endpoint

    payload = {  # Configure the streaming inference request
        "model": "qwen2.5:3b",  # Select the installed local LLM
        "messages": [
            {
                "role": "system",
                "content": "You are a concise AI research assistant.",
            },
            {
                "role": "user",
                "content": "Explain artificial intelligence in three short sentences.",
            },
        ],
        "stream": True,  # Enable progressive response streaming
        "options": {
            "temperature": 0.1,  # Reduce response randomness
            "num_predict": 128,  # Limit the generated output length
        },
    }

    chunks = []  # Store all received text chunks

    chunk_intervals = []  # Store time intervals between text chunks

    first_text_time = None  # Initialize the first text arrival timestamp

    previous_chunk_time = None  # Initialize the previous chunk timestamp

    final_data = None  # Initialize the final Ollama completion record

    print("\n===== VOXEVAL AI STREAMING VERIFICATION =====\n")  # Display the experiment heading

    print("Model: qwen2.5:3b")  # Display the selected language model

    print("Streaming enabled: True\n")  # Display the streaming configuration

    async with httpx.AsyncClient(timeout=300.0) as client:  # Create an asynchronous HTTP client

        start_time = time.perf_counter()  # Record the inference request start time

        async with client.stream("POST", url, json=payload) as response:  # Open the streaming HTTP connection

            response.raise_for_status()  # Raise an exception for unsuccessful HTTP responses

            print("AI Response:\n")  # Display the response heading

            async for line in response.aiter_lines():  # Receive newline-delimited JSON records progressively

                if not line.strip():  # Check for empty response lines

                    continue  # Ignore empty response lines

                data = json.loads(line)  # Convert the received JSON record into a Python dictionary

                if data.get("error"):  # Check for an Ollama streaming error

                    raise RuntimeError(data["error"])  # Stop processing the failed inference

                message = data.get("message", {})  # Extract the generated message object

                content = message.get("content", "")  # Extract the generated text chunk

                if content:  # Process non-empty text chunks

                    current_time = time.perf_counter()  # Record the current chunk arrival time

                    if first_text_time is None:  # Detect the first received text chunk

                        first_text_time = current_time  # Record the first text arrival timestamp

                    if previous_chunk_time is not None:  # Check whether an earlier chunk exists

                        interval = current_time - previous_chunk_time  # Calculate the inter-chunk arrival interval

                        chunk_intervals.append(interval)  # Store the measured interval

                    previous_chunk_time = current_time  # Update the previous chunk timestamp

                    chunks.append(content)  # Preserve the received text chunk

                    print(content, end="", flush=True)  # Display generated text immediately

                if data.get("done") is True:  # Detect the final Ollama completion record

                    final_data = data  # Preserve the final inference metrics

                    break  # Stop processing the completed stream

        end_time = time.perf_counter()  # Record the inference completion timestamp

    if final_data is None:  # Check whether Ollama completed the response

        raise RuntimeError("Streaming ended without a completion record.")  # Reject an incomplete stream

    if first_text_time is None:  # Check whether any generated text was received

        raise RuntimeError("No generated text was received.")  # Reject an empty response

    complete_response = "".join(chunks)  # Reconstruct the complete AI response

    ttft = first_text_time - start_time  # Calculate the observable first-text latency

    total_latency = end_time - start_time  # Calculate total measured streaming latency

    generated_tokens = final_data.get("eval_count", 0)  # Retrieve the actual generated token count

    prompt_tokens = final_data.get("prompt_eval_count", 0)  # Retrieve the processed input token count

    generation_time = final_data.get("eval_duration", 0) / 1_000_000_000  # Convert generation nanoseconds into seconds

    model_load_time = final_data.get("load_duration", 0) / 1_000_000_000  # Convert model loading nanoseconds into seconds

    tokens_per_second = generated_tokens / generation_time if generation_time > 0 else 0.0  # Calculate generation throughput

    average_chunk_interval = sum(chunk_intervals) / len(chunk_intervals) if chunk_intervals else None  # Calculate average inter-chunk latency

    metrics = {  # Prepare the structured streaming research metrics
        "model": final_data.get("model", payload["model"]),
        "streaming_success": True,
        "ttft_approximation_seconds": round(ttft, 4),
        "total_latency_seconds": round(total_latency, 4),
        "generation_time_seconds": round(generation_time, 4),
        "model_load_time_seconds": round(model_load_time, 4),
        "prompt_tokens": prompt_tokens,
        "generated_tokens": generated_tokens,
        "tokens_per_second": round(tokens_per_second, 4),
        "received_text_chunks": len(chunks),
        "average_inter_chunk_latency_seconds": (
            round(average_chunk_interval, 4)
            if average_chunk_interval is not None
            else None
        ),
        "completion_reason": final_data.get("done_reason", "unknown"),
        "response_characters": len(complete_response),
    }

    print("\n\n===== STREAMING RESEARCH METRICS =====\n")  # Display the metrics heading

    print(json.dumps(metrics, indent=4))  # Display the measured metrics in JSON format

    assert complete_response.strip(), "The generated response is empty."  # Verify meaningful generated text

    assert len(chunks) > 0, "No streaming chunks were received."  # Verify streaming chunk reception

    assert 0 <= ttft <= total_latency, "Invalid first-text latency."  # Verify timing consistency

    print("\n[PASS] Native Ollama streaming verified successfully.")  # Confirm successful streaming verification


if __name__ == "__main__":  # Execute the experiment only when this script is run directly

    asyncio.run(verify_streaming())  # Start the asynchronous streaming experiment
