
import time  # Import high-resolution performance measurement utilities

import httpx  # Import the HTTP client for communicating with Ollama


class OllamaChatError(RuntimeError):  # Define a custom exception for inference failures

    pass  # Inherit standard runtime exception behaviour


class OllamaChatService:  # Define the multi-turn Ollama chat service

    def __init__(  # Initialize the service configuration
        self,
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 300.0,
    ):

        self.base_url = base_url.rstrip("/")  # Normalize the Ollama server URL

        self.timeout = timeout  # Store the maximum HTTP request duration


    @staticmethod  # Define a utility method independent of instance configuration
    def nanoseconds_to_seconds(value: int | float) -> float:

        return float(value) / 1_000_000_000  # Convert nanoseconds into seconds


    async def chat(  # Define the asynchronous multi-turn inference method
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 256,
    ) -> dict:

        payload = {  # Construct the Ollama API request
            "model": model,  # Select the requested language model
            "messages": messages,  # Supply the complete conversation context
            "stream": False,  # Request a complete non-streaming response
            "options": {
                "temperature": temperature,  # Configure response randomness
                "num_predict": max_tokens,  # Configure maximum output tokens
            },
        }

        start_time = time.perf_counter()  # Record the request start time

        try:  # Begin protected HTTP communication

            async with httpx.AsyncClient(timeout=self.timeout) as client:  # Create an asynchronous HTTP client

                response = await client.post(  # Send the inference request
                    f"{self.base_url}/api/chat",
                    json=payload,
                )

                response.raise_for_status()  # Reject unsuccessful HTTP responses

                data = response.json()  # Parse the JSON inference response

        except httpx.TimeoutException as exc:  # Handle inference timeout errors

            raise OllamaChatError("Ollama inference timed out.") from exc  # Report the timeout

        except httpx.HTTPStatusError as exc:  # Handle unsuccessful HTTP status codes

            raise OllamaChatError(  # Report the unsuccessful Ollama response
                f"Ollama returned HTTP {exc.response.status_code}."
            ) from exc

        except httpx.RequestError as exc:  # Handle network and connectivity errors

            raise OllamaChatError("Unable to connect to Ollama.") from exc  # Report connection failure

        except ValueError as exc:  # Handle malformed JSON responses

            raise OllamaChatError("Ollama returned invalid JSON.") from exc  # Report invalid response data

        elapsed_time = time.perf_counter() - start_time  # Calculate total request latency

        if not isinstance(data, dict) or data.get("error"):  # Check for invalid inference results

            raise OllamaChatError("Ollama returned an inference error.")  # Reject unsuccessful inference

        message = data.get("message", {})  # Extract the generated message object

        if not isinstance(message, dict):  # Validate the returned message structure

            raise OllamaChatError("Invalid Ollama message structure.")  # Reject malformed message data

        content = message.get("content", "")  # Extract the assistant response text

        if not isinstance(content, str) or not content.strip():  # Check whether a valid response was generated

            raise OllamaChatError("Ollama returned an empty response.")  # Reject empty model responses

        generation_time = self.nanoseconds_to_seconds(data.get("eval_duration", 0))  # Calculate token generation duration

        generated_tokens = int(data.get("eval_count", 0))  # Extract the generated token count

        prompt_tokens = int(data.get("prompt_eval_count", 0))  # Extract the processed input token count

        tokens_per_second = generated_tokens / generation_time if generation_time > 0 else 0.0  # Calculate generation throughput

        return {  # Return the response and measured inference metrics
            "model": data.get("model", model),  # Return the model used for inference
            "response": content.strip(),  # Return the generated assistant response
            "metrics": {
                "response_time_seconds": round(elapsed_time, 4),  # Store measured request latency
                "generation_time_seconds": round(generation_time, 4),  # Store token generation duration
                "model_load_time_seconds": round(self.nanoseconds_to_seconds(data.get("load_duration", 0)), 4),  # Store model loading duration
                "prompt_tokens": prompt_tokens,  # Store input token count
                "generated_tokens": generated_tokens,  # Store output token count
                "tokens_per_second": round(tokens_per_second, 4),  # Store generation throughput
                "total_duration_seconds": round(self.nanoseconds_to_seconds(data.get("total_duration", 0)), 4),  # Store Ollama's total duration
            },
        }


ollama_chat_service = OllamaChatService()  # Create the shared Ollama chat service instance
