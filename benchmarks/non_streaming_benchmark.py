
import asyncio  # Import asynchronous execution and deadline enforcement
import time  # Import high-resolution performance measurement
from uuid import uuid4  # Import unique research identifiers
from datetime import datetime, timezone  # Import UTC timestamps

import httpx  # Import the asynchronous HTTP client

from backend.app.core.config import settings  # Import centralized application settings
from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import research configuration
from backend.app.services.streaming_metrics_service import streaming_metrics_service  # Reuse metric validation


class NonStreamingBenchmarkError(RuntimeError):  # Define research inference errors
    pass  # Inherit standard runtime exception behaviour


class NonStreamingBenchmark:  # Define the independent non-streaming research engine

    def __init__(
        self,
        config: BenchmarkConfig,
        base_url: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.config = config.model_copy(deep=True)  # Snapshot the experiment configuration

        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")  # Configure the Ollama endpoint

        self.transport = transport  # Allow controlled HTTP mocking during automated tests

        self.experiment_id = str(uuid4())  # Generate a unique experiment identifier

        self.total_timeout = self.config.streaming_policy.total_timeout_seconds  # Reuse the research total deadline

    @staticmethod
    def calculate_metrics(
        data: dict,
        elapsed_seconds: float,
        response_text: str,
        requested_model: str,
    ) -> dict:  # Normalize the original Ollama research measurements

        validator = streaming_metrics_service  # Reuse existing validated metric conversion

        server_duration = validator.nanoseconds_to_seconds(data.get("total_duration"))  # Convert server duration

        load_duration = validator.nanoseconds_to_seconds(data.get("load_duration"))  # Convert model loading duration

        prompt_duration = validator.nanoseconds_to_seconds(data.get("prompt_eval_duration"))  # Convert prompt processing duration

        generation_duration = validator.nanoseconds_to_seconds(data.get("eval_duration"))  # Convert generation duration

        prompt_tokens = validator.validate_token_count(data.get("prompt_eval_count"))  # Validate input token count

        generated_tokens = validator.validate_token_count(data.get("eval_count"))  # Validate output token count

        throughput = None  # Preserve unavailable throughput measurements

        if generated_tokens is not None and generation_duration is not None and generation_duration > 0:
            throughput = generated_tokens / generation_duration  # Calculate generated tokens per second

        reason = data.get("done_reason") or "unknown"  # Identify the completion reason

        truncated = True if reason == "length" else False if reason == "stop" else None  # Identify token-limit truncation

        duration_difference = (
            elapsed_seconds - server_duration
            if server_duration is not None
            else None
        )  # Calculate the signed client-server duration difference

        return {
            "model": data.get("model") or requested_model,
            "inference_mode": "non_streaming",
            "client_first_text_seconds": elapsed_seconds,
            "ttft_approximation_seconds": None,
            "total_latency_seconds": elapsed_seconds,
            "server_total_duration_seconds": server_duration,
            "model_load_time_seconds": load_duration,
            "prompt_processing_seconds": prompt_duration,
            "generation_time_seconds": generation_duration,
            "prompt_tokens": prompt_tokens,
            "generated_tokens": generated_tokens,
            "tokens_per_second": throughput,
            "chunk_count": None,
            "inter_chunk_samples": None,
            "mean_inter_chunk_seconds": None,
            "median_inter_chunk_seconds": None,
            "p95_inter_chunk_seconds": None,
            "max_inter_chunk_seconds": None,
            "client_server_duration_difference_seconds": duration_difference,
            "response_characters": len(response_text),
            "completion_reason": reason,
            "response_truncated": truncated,
        }  # Return normalized research metrics without inventing unavailable measurements

    async def run_single(
        self,
        prompt: BenchmarkPrompt,
        repetition: int,
    ) -> dict:  # Execute one independent non-streaming inference request

        benchmark_started = time.perf_counter()  # Measure the complete benchmark operation

        messages = [
            {"role": "system", "content": self.config.system_prompt},
            {"role": "user", "content": prompt.text},
        ]  # Construct the same conversation used by the streaming benchmark

        payload = {
            "model": self.config.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.config.temperature,
                "num_predict": self.config.max_tokens,
            },
        }  # Construct the equivalent non-streaming Ollama request

        record = {
            "experiment_id": self.experiment_id,
            "run_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prompt_id": prompt.prompt_id,
            "category": prompt.category,
            "prompt": prompt.text,
            "system_prompt": self.config.system_prompt,
            "requested_model": self.config.model,
            "repetition": repetition,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "inference_mode": "non_streaming",
            "timeout_policy": {
                "total_timeout_seconds": self.total_timeout,
                "first_text_timeout_seconds": None,
                "idle_timeout_seconds": None,
            },
        }  # Preserve the experiment configuration and observation identity

        try:
            request_started = time.perf_counter()  # Start client-observed inference timing

            async with asyncio.timeout(self.total_timeout):  # Enforce the complete research request deadline

                async with httpx.AsyncClient(
                    timeout=self.total_timeout,
                    transport=self.transport,
                ) as client:  # Initialize the independent HTTP connection

                    response = await client.post(
                        f"{self.base_url}/api/chat",
                        json=payload,
                    )  # Execute the native non-streaming inference request

                    response.raise_for_status()  # Reject unsuccessful HTTP responses

                    data = response.json()  # Decode the complete inference response

            elapsed_seconds = round(
                time.perf_counter() - request_started,
                4,
            )  # Measure client-observed completion latency

            if not isinstance(data, dict):  # Validate the returned JSON structure
                raise NonStreamingBenchmarkError("Invalid Ollama response structure.")

            if data.get("error"):  # Detect upstream inference errors
                raise NonStreamingBenchmarkError(str(data["error"]))

            if data.get("done") is not True:  # Require a completed inference response
                raise NonStreamingBenchmarkError("Inference did not complete.")

            message = data.get("message")  # Extract the generated message

            if not isinstance(message, dict):  # Validate the message structure
                raise NonStreamingBenchmarkError("Invalid Ollama message structure.")

            content = message.get("content")  # Extract the original generated text

            if not isinstance(content, str) or not content.strip():  # Reject empty generated responses
                raise NonStreamingBenchmarkError("Ollama returned an empty response.")

            metrics = self.calculate_metrics(
                data=data,
                elapsed_seconds=elapsed_seconds,
                response_text=content,
                requested_model=self.config.model,
            )  # Calculate comparable research measurements

            record.update({
                "success": True,
                "response": content,
                "metrics": metrics,
                "error_type": None,
                "error_message": None,
            })  # Preserve the successful research observation

        except Exception as exc:  # Preserve failed inference observations

            record.update({
                "success": False,
                "response": None,
                "metrics": None,
                "error_type": type(exc).__name__,
                "error_message": str(exc) or type(exc).__name__,
            })  # Record the failure without silently discarding it

        record["benchmark_elapsed_seconds"] = round(
            time.perf_counter() - benchmark_started,
            4,
        )  # Record the complete benchmark operation duration

        return record  # Return the structured research observation
