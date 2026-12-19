import asyncio  # Import asynchronous execution

import time  # Import high-resolution performance measurement

from uuid import uuid4  # Import unique research experiment identifiers

from datetime import datetime, timezone  # Import UTC experiment timestamps

from contextlib import aclosing  # Import asynchronous generator cleanup

from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import validated experiment configuration

from backend.app.schemas.streaming import StreamChunkEvent, StreamCompletionEvent  # Import structured inference events

from backend.app.services.ollama_stream_service import OllamaStreamService  # Import the configurable streaming inference service

from backend.app.services.streaming_metrics_service import streaming_metrics_service  # Reuse validated research metrics


class LLMBenchmark:  # Define the reusable research benchmarking engine

    def __init__(self, config: BenchmarkConfig):

        self.config = config.model_copy(deep=True)  # Snapshot the controlled experiment configuration

        self.stream_service = OllamaStreamService(deadline_policy=self.config.streaming_policy)  # Apply research-only deadlines

        self.experiment_id = str(uuid4())  # Assign a unique identifier to the experiment


    async def run_single(
        self,
        prompt: BenchmarkPrompt,
        repetition: int,
    ) -> dict:  # Execute one independent benchmark request

        started = time.perf_counter()  # Record the benchmark request start time

        timestamp = datetime.now(timezone.utc).isoformat()  # Record the experiment timestamp

        chunks = []  # Initialize the generated text chunk collection

        completion = None  # Initialize the inference completion event

        messages = [
            {
                "role": "system",
                "content": self.config.system_prompt,
            },
            {
                "role": "user",
                "content": prompt.text,
            },
        ]  # Construct an independent standardized conversation

        record = {
            "experiment_id": self.experiment_id,
            "run_id": str(uuid4()),
            "timestamp": timestamp,
            "prompt_id": prompt.prompt_id,
            "category": prompt.category,
            "prompt": prompt.text,
            "system_prompt": self.config.system_prompt,
            "requested_model": self.config.model,
            "repetition": repetition,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "streaming_policy": self.config.streaming_policy.model_dump(mode="json"),  # Record the configured deadlines
        }  # Preserve reproducible experiment metadata

        try:

            stream = self.stream_service.stream_chat(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )  # Execute the controlled inference request

            async with aclosing(stream) as events:  # Guarantee streaming generator cleanup

                async for event in events:  # Consume structured inference events

                    if isinstance(event, StreamChunkEvent):  # Detect generated text

                        chunks.append(event)  # Preserve the chunk for research metrics

                    elif isinstance(event, StreamCompletionEvent):  # Detect successful inference completion    

                        completion = event  # Preserve the final inference result

                        break  # Stop after successful completion

            if completion is None:  # Detect an incomplete inference stream

                raise RuntimeError(
                    "Benchmark inference did not complete."
                )  # Reject an incomplete experiment

            metrics = streaming_metrics_service.calculate(
                chunks=chunks,
                completion=completion,
            )  # Calculate validated inference performance metrics

            record.update({
                "success": True,
                "response": completion.response,
                "metrics": metrics.model_dump(mode="json"),
                "error_type": None,
                "error_message": None,
            })  # Store the successful research observation

        except Exception as exc:  # Record failed experiments without silently discarding them

            record.update({
                "success": False,
                "response": None,
                "metrics": None,
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            })  # Preserve failure information for later analysis

        record["benchmark_elapsed_seconds"] = round(
            time.perf_counter() - started,
            4,
        )  # Measure total benchmark execution overhead and inference duration

        return record  # Return the structured research observation


    async def warmup(self) -> None:  # Perform unrecorded model warm-up requests

        warmup_prompt = BenchmarkPrompt(
            prompt_id="WARMUP",
            category="warmup",
            text="Define machine learning in one short sentence.",
        )  # Define a standardized warm-up prompt

        for index in range(self.config.warmup_runs):  # Execute the configured warm-up requests

            result = await self.run_single(
                warmup_prompt,
                index + 1,
            )  # Execute an unrecorded inference request

            if not result["success"]:  # Detect warm-up failure

                raise RuntimeError(
                    f"Warm-up failed: {result['error_message']}"
                )  # Stop benchmarking when the model cannot initialize

            print(
                f"[PASS] Warm-up {index + 1} completed."
            )  # Confirm successful model warm-up

            await asyncio.sleep(
                self.config.cooldown_seconds
            )  # Allow a controlled interval before the next request


    async def run(
        self,
        prompts: list[BenchmarkPrompt],
    ) -> list[dict]:  # Execute the complete repeated-inference experiment

        if not prompts:  # Reject an empty benchmark dataset

            raise ValueError("At least one benchmark prompt is required.")  # Report invalid configuration      

        results = []  # Initialize the recorded experiment collection

        total_runs = len(prompts) * self.config.repetitions  # Calculate the total number of observations       

        print("Experiment ID:", self.experiment_id)  # Display the unique experiment identifier

        print("Total recorded runs:", total_runs)  # Display the experiment size

        await self.warmup()  # Initialize the model before recorded experiments

        for repetition in range(1, self.config.repetitions + 1):  # Repeat the standardized prompt sequence     

            for prompt in prompts:  # Execute each benchmark prompt independently

                print(
                    f"\nRun {len(results) + 1}/{total_runs} | "
                    f"{prompt.prompt_id} | Repetition {repetition}"
                )  # Display current experiment progress

                result = await self.run_single(
                    prompt,
                    repetition,
                )  # Execute one controlled research observation

                results.append(result)  # Preserve successful and failed observations

                if result["success"]:  # Detect successful inference

                    metrics = result["metrics"]  # Extract validated performance metrics

                    print(
                        "First-text latency:",
                        metrics["ttft_approximation_seconds"],
                        "seconds",
                    )  # Display first-text latency

                    print(
                        "Total latency:",
                        metrics["total_latency_seconds"],
                        "seconds",
                    )  # Display total inference latency

                    print(
                        "Tokens/sec:",
                        metrics["tokens_per_second"],
                    )  # Display generation throughput

                    print(
                        "Generated tokens:",
                        metrics["generated_tokens"],
                    )  # Display generated token count

                else:

                    print(
                        "[FAILED]",
                        result["error_type"],
                        result["error_message"],
                    )  # Display the recorded experiment failure

                if len(results) < total_runs:  # Avoid unnecessary delay after the final experiment

                    await asyncio.sleep(
                        self.config.cooldown_seconds
                    )  # Apply the configured interval between experiments

        return results  # Return all recorded research observations

