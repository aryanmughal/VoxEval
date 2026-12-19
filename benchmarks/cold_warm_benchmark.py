
import asyncio  # Import asynchronous execution

from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import validated research configuration

from benchmarks.llm_benchmark import LLMBenchmark  # Reuse the verified benchmark engine

from benchmarks.model_residency import model_residency_service  # Import model residency management


class ColdWarmBenchmark:  # Define paired cold and warm inference experiments

    def __init__(self, config: BenchmarkConfig):

        self.config = config  # Preserve the controlled experiment configuration

        self.benchmark = LLMBenchmark(config)  # Initialize the existing benchmark engine

        self.residency = model_residency_service  # Preserve the model residency service


    async def run_condition(
        self,
        prompt: BenchmarkPrompt,
        pair_number: int,
        condition: str,
    ) -> dict:  # Execute one verified experimental condition

        expected_loaded = condition == "warm"  # Define the required model residency state

        loaded_before = await self.residency.is_loaded(
            self.config.model
        )  # Inspect residency immediately before inference

        if loaded_before != expected_loaded:  # Reject an invalid experimental condition

            raise RuntimeError(
                f"Invalid model residency for {condition} inference."
            )  # Prevent incorrectly labelled research observations

        result = await self.benchmark.run_single(
            prompt=prompt,
            repetition=pair_number,
        )  # Execute the existing controlled inference benchmark

        result["pair_number"] = pair_number  # Preserve the paired experiment identifier

        result["condition"] = condition  # Label the cold or warm observation

        result["model_loaded_before"] = loaded_before  # Preserve verified initial residency

        result["model_loaded_after"] = await self.residency.is_loaded(
            self.config.model
        )  # Inspect residency after inference

        return result  # Return the complete research observation


    def print_result(self, result: dict) -> None:  # Display one experimental observation

        print("Condition:", result["condition"])  # Display the experimental condition

        print("Loaded before:", result["model_loaded_before"])  # Display verified initial residency

        print("Loaded after:", result["model_loaded_after"])  # Display final model residency

        if not result["success"]:  # Detect unsuccessful inference

            print(
                "[FAILED]",
                result["error_type"],
                result["error_message"],
            )  # Display the recorded failure

            return  # Avoid accessing unavailable metrics

        metrics = result["metrics"]  # Extract the validated research metrics

        print(
            "First-text latency:",
            metrics["ttft_approximation_seconds"],
            "seconds",
        )  # Display conversational responsiveness

        print(
            "Total latency:",
            metrics["total_latency_seconds"],
            "seconds",
        )  # Display complete inference latency

        print(
            "Model loading time:",
            metrics["model_load_time_seconds"],
            "seconds",
        )  # Display model initialization overhead

        print(
            "Prompt processing time:",
            metrics["prompt_processing_seconds"],
            "seconds",
        )  # Display input processing duration

        print(
            "Generation throughput:",
            metrics["tokens_per_second"],
            "tokens/sec",
        )  # Display generation throughput

        print(
            "Generated tokens:",
            metrics["generated_tokens"],
        )  # Display generated response length


    async def run(
        self,
        prompt: BenchmarkPrompt,
        results: list[dict] | None = None,
    ) -> list[dict]:  # Execute all paired cold and warm experiments

        if results is None:  # Check whether an external observation collection was supplied

            results = []  # Initialize a new collection when required

        for pair_number in range(
            1, self.config.repetitions + 1
        ):  # Execute each configured experiment pair

            print(
                f"\n===== EXPERIMENT PAIR {pair_number} ====="
            )  # Display the current experiment pair

            print("Unloading model...")  # Announce cold-state preparation

            await self.residency.unload_model(
                self.config.model
            )  # Request verified model unloading

            await self.residency.wait_for_state(
                model=self.config.model,
                expected_loaded=False,
            )  # Confirm the model is not resident

            print("\n--- COLD INFERENCE ---")  # Display the cold experiment heading

            cold_result = await self.run_condition(
                prompt=prompt,
                pair_number=pair_number,
                condition="cold",
            )  # Execute cold inference

            results.append(cold_result)  # Preserve the cold observation

            self.print_result(cold_result)  # Display the cold research metrics

            if not cold_result["success"]:  # Detect a failed cold inference

                print("[SKIPPED] Warm request for this pair.")  # Avoid an invalid warm comparison

                continue  # Proceed to the next experiment pair

            await self.residency.wait_for_state(
                model=self.config.model,
                expected_loaded=True,
            )  # Confirm the model remains resident

            await asyncio.sleep(
                self.config.cooldown_seconds
            )  # Apply the controlled interval

            print("\n--- WARM INFERENCE ---")  # Display the warm experiment heading

            warm_result = await self.run_condition(
                prompt=prompt,
                pair_number=pair_number,
                condition="warm",
            )  # Execute warm inference

            results.append(warm_result)  # Preserve the warm observation

            self.print_result(warm_result)  # Display the warm research metrics

            if pair_number < self.config.repetitions:  # Check whether another pair remains

                await asyncio.sleep(
                    self.config.cooldown_seconds
                )  # Apply the controlled interval

        return results  # Return all completed experimental observations
