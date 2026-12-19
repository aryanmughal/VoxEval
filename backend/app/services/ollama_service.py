
import time  # Import high-resolution timing utilities

import httpx  # Import the asynchronous HTTP client

from backend.app.core.config import settings  # Import centralized application settings

from backend.app.schemas.chat import ChatRequest, ChatResponse, PerformanceMetrics  # Import validated data schemas


class OllamaService:  # Define a service for communicating with Ollama

    async def list_models(self) -> list[dict]:  # Define an asynchronous function to retrieve installed models

        url = f"{settings.ollama_base_url}/api/tags"  # Construct the model listing endpoint

        async with httpx.AsyncClient(timeout=10.0) as client:  # Create an asynchronous HTTP client

            response = await client.get(url)  # Send a GET request to Ollama

            response.raise_for_status()  # Raise an exception for unsuccessful responses

            data = response.json()  # Convert the JSON response into a Python dictionary

            return data.get("models", [])  # Return the available model list


    async def generate(self, request: ChatRequest) -> ChatResponse:  # Define the text generation function

        model_name = request.model or settings.ollama_model  # Select the requested or default model

        url = f"{settings.ollama_base_url}/api/generate"  # Construct the text generation endpoint

        payload = {  # Build the JSON request body
            "model": model_name,  # Specify the language model
            "prompt": request.prompt,  # Pass the user's input prompt
            "stream": False,  # Request the complete response
            "options": {  # Define model generation parameters
                "temperature": request.temperature,  # Control token sampling randomness
                "num_predict": request.max_tokens,  # Limit generated output tokens
            },
        }

        start_time = time.perf_counter()  # Record the request start time

        async with httpx.AsyncClient(timeout=settings.ollama_timeout) as client:  # Create the HTTP client

            response = await client.post(url, json=payload)  # Send the generation request

            response.raise_for_status()  # Check whether the request succeeded

            result = response.json()  # Convert the response into a Python dictionary

        elapsed_time = time.perf_counter() - start_time  # Calculate total request latency

        generated_text = result.get("response", "")  # Extract the generated text

        if not generated_text.strip():  # Check whether usable text was returned
            raise ValueError("Ollama returned an empty response.")  # Report invalid model output

        generated_tokens = result.get("eval_count", 0)  # Extract the output token count

        prompt_tokens = result.get("prompt_eval_count", 0)  # Extract the input token count

        generation_time = result.get("eval_duration", 0) / 1_000_000_000  # Convert nanoseconds to seconds

        load_time = result.get("load_duration", 0) / 1_000_000_000  # Convert model loading duration to seconds

        tokens_per_second = generated_tokens / generation_time if generation_time > 0 else 0.0  # Calculate throughput safely

        metrics = PerformanceMetrics(  # Create a validated performance metrics object
            response_time_seconds=round(elapsed_time, 4),  # Store complete request latency
            generation_time_seconds=round(generation_time, 4),  # Store generation duration
            generated_tokens=generated_tokens,  # Store output token count
            prompt_tokens=prompt_tokens,  # Store input token count
            tokens_per_second=round(tokens_per_second, 4),  # Store generation throughput
            model_load_time_seconds=round(load_time, 4),  # Store model loading duration
        )

        return ChatResponse(  # Return the validated application response
            model=result.get("model", model_name),  # Include the actual model name
            prompt=request.prompt,  # Include the original prompt
            response=generated_text,  # Include the generated text
            metrics=metrics,  # Include the measured performance statistics
            success=True,  # Indicate successful execution
        )


ollama_service = OllamaService()  # Create the shared Ollama service instance
