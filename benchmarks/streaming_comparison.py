
import asyncio  # Import asynchronous execution
from uuid import uuid4  # Import unique experiment identifiers
from datetime import datetime, timezone  # Import UTC timestamps

from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import experiment configuration
from benchmarks.llm_benchmark import LLMBenchmark  # Import the streaming benchmark engine
from benchmarks.non_streaming_benchmark import NonStreamingBenchmark  # Import the non-streaming benchmark engine
from benchmarks.model_residency import model_residency_service  # Reuse model residency verification


class StreamingComparison:  # Define the controlled comparison engine

    def __init__(self, config: BenchmarkConfig):

        self.config = config.model_copy(deep=True)  # Preserve the experiment configuration

        self.experiment_id = str(uuid4())  # Generate a shared experiment identifier

        self.streaming = LLMBenchmark(self.config)  # Initialize streaming inference

        self.non_streaming = NonStreamingBenchmark(self.config)  # Initialize non-streaming inference

        self.streaming.experiment_id = self.experiment_id  # Synchronize streaming experiment identity

        self.non_streaming.experiment_id = self.experiment_id  # Synchronize non-streaming experiment identity

        self.residency = model_residency_service  # Reuse the existing residency service

    @staticmethod
    def execution_order(pair_number: int) -> tuple[str, str]:

        if pair_number < 1:  # Validate the experiment pair number
            raise ValueError("Pair number must be positive.")

        if pair_number % 2 == 1:  # Select streaming first for odd-numbered pairs
            return ("streaming", "non_streaming")

        return ("non_streaming", "streaming")  # Reverse the order for even-numbered pairs

    @staticmethod
    def normalize_record(record: dict, mode: str) -> dict:

        if mode not in ("streaming", "non_streaming"):  # Validate the inference mode
            raise ValueError("Unsupported inference mode.")

        normalized = dict(record)  # Preserve the original observation

        normalized["inference_mode"] = mode  # Record the evaluated inference mode

        if not normalized.get("success"):  # Preserve failed observations
            return normalized

        metrics = dict(normalized["metrics"])  # Copy the original research measurements

        metrics["inference_mode"] = mode  # Record the inference mode inside metrics

        if mode == "streaming":  # Normalize streaming first-text availability

            metrics["client_first_text_seconds"] = metrics["ttft_approximation_seconds"]  # Preserve observed first-text timing

        else:

            metrics["client_first_text_seconds"] = metrics["total_latency_seconds"]  # Record complete-response availability

            metrics["ttft_approximation_seconds"] = None  # Preserve unavailable internal first-token timing

        normalized["metrics"] = metrics  # Store the normalized measurements

        return normalized  # Return the independent observation

    async def run_condition(
        self,
        prompt: BenchmarkPrompt,
        repetition: int,
        pair_number: int,
        mode: str,
        order_position: int,
    ) -> dict:

        if mode not in ("streaming", "non_streaming"):  # Reject unsupported inference modes
            raise ValueError("Unsupported inference mode.")

        loaded_before = None  # Initialize pre-inference residency information

        loaded_after = None  # Initialize post-inference residency information

        record = {
            "experiment_id": self.experiment_id,
            "run_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prompt_id": prompt.prompt_id,
            "category": prompt.category,
            "prompt": prompt.text,
            "requested_model": self.config.model,
            "repetition": repetition,
            "success": False,
            "response": None,
            "metrics": None,
            "request_attempted": False,
        }  # Initialize the planned research observation

        try:

            loaded_before = await self.residency.is_loaded(self.config.model)  # Verify model residency before inference

            if not loaded_before:  # Reject a cold request from the warm comparison
                raise RuntimeError("Model is not resident before inference.")

            engine = self.streaming if mode == "streaming" else self.non_streaming  # Select the requested inference engine

            record["request_attempted"] = True  # Mark the inference request as attempted

            result = await engine.run_single(prompt, repetition)  # Execute one independent inference request

            record.update(result)  # Preserve the complete inference result

            record = self.normalize_record(record, mode)  # Normalize comparable research measurements

        except Exception as exc:  # Preserve inference and residency failures

            record.update({
                "success": False,
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            })  # Store the failure information

        residency_error = None  # Initialize post-inference verification error

        if record["request_attempted"]:  # Inspect residency after attempted inference

            try:

                loaded_after = await self.residency.is_loaded(self.config.model)  # Verify final model residency

            except Exception as exc:

                residency_error = str(exc)  # Preserve the verification failure without discarding inference metrics

        record.update({
            "experiment_id": self.experiment_id,
            "pair_number": pair_number,
            "inference_mode": mode,
            "order_position": order_position,
            "model_loaded_before": loaded_before,
            "model_loaded_after": loaded_after,
            "residency_error": residency_error,
            "eligible_for_comparison": (
                record["success"] is True
                and loaded_before is True
                and loaded_after is True
            ),
        })  # Preserve experimental conditions and eligibility

        return record  # Return the complete research observation

    async def run(
        self,
        prompts: list[BenchmarkPrompt],
        results: list[dict] | None = None,
    ) -> list[dict]:

        if not prompts:  # Reject an empty prompt dataset
            raise ValueError("At least one prompt is required.")

        if len({prompt.prompt_id for prompt in prompts}) != len(prompts):  # Require unique prompt identifiers
            raise ValueError("Prompt identifiers must be unique.")

        if results is None:  # Initialize an independent observation collection
            results = []

        if results:  # Prevent accidental mixing of separate experiments
            raise ValueError("The results collection must initially be empty.")

        expected = len(prompts) * self.config.repetitions * 2  # Calculate the expected observation count

        await self.streaming.warmup()  # Perform unrecorded model initialization

        if not await self.residency.is_loaded(self.config.model):  # Verify warm-up established model residency
            raise RuntimeError("Model is not resident after warm-up.")

        pair_number = 0  # Initialize the matched pair counter

        for repetition in range(1, self.config.repetitions + 1):  # Repeat the complete prompt dataset

            for prompt in prompts:  # Evaluate every standardized prompt

                pair_number += 1  # Assign the next matched experiment pair

                order = self.execution_order(pair_number)  # Determine counterbalanced execution order

                print(f"\n===== PAIR {pair_number} | {prompt.prompt_id} =====")  # Display experiment progress

                for position, mode in enumerate(order, start=1):  # Execute both inference modes sequentially

                    record = await self.run_condition(
                        prompt=prompt,
                        repetition=repetition,
                        pair_number=pair_number,
                        mode=mode,
                        order_position=position,
                    )  # Execute the controlled research observation

                    results.append(record)  # Preserve successful and failed observations

                    print(f"\n{len(results)}/{expected} | {mode}")  # Display the current observation number

                    if record["success"]:  # Display successful inference measurements

                        metrics = record["metrics"]  # Extract normalized research metrics

                        print("First-text availability:", metrics["client_first_text_seconds"], "seconds")  # Display user-visible text latency

                        print("Total latency:", metrics["total_latency_seconds"], "seconds")  # Display completion latency

                        print("Tokens/sec:", metrics["tokens_per_second"])  # Display generation throughput

                        print("Generated tokens:", metrics["generated_tokens"])  # Display generated response length

                        print("Eligible:", record["eligible_for_comparison"])  # Display research eligibility

                    else:

                        print("[FAILED]", record["error_type"], record["error_message"])  # Display the recorded failure

                    if len(results) < expected:  # Avoid unnecessary final cooldown

                        await asyncio.sleep(self.config.cooldown_seconds)  # Maintain the configured request interval

        return results  # Return the complete experiment dataset
