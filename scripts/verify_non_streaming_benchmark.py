
import asyncio  # Import asynchronous execution
import json  # Import structured research output formatting

from benchmarks.benchmark_config import BenchmarkConfig, BENCHMARK_PROMPTS  # Import standardized research prompts
from benchmarks.non_streaming_benchmark import NonStreamingBenchmark  # Import the new research inference engine


async def main():  # Define the live verification workflow

    config = BenchmarkConfig(
        experiment_name="VoxEval AI Non-Streaming Verification",
        model="qwen2.5:3b",
        temperature=0.1,
        max_tokens=128,
        repetitions=1,
        warmup_runs=0,
        cooldown_seconds=1.0,
    )  # Configure a lightweight initial verification experiment

    benchmark = NonStreamingBenchmark(config)  # Initialize the independent research engine

    results = []  # Initialize the observation collection

    print("\n===== VOXEVAL AI NON-STREAMING VERIFICATION =====")  # Display the experiment heading

    print("Experiment ID:", benchmark.experiment_id)  # Display the unique experiment identifier

    print("Model:", config.model)  # Display the evaluated language model

    print("Total requests:", len(BENCHMARK_PROMPTS))  # Display the verification sample size

    for index, prompt in enumerate(BENCHMARK_PROMPTS, start=1):  # Execute each standardized research prompt

        print(f"\n===== REQUEST {index} =====")  # Display request progress

        print("Prompt:", prompt.text)  # Display the standardized prompt

        result = await benchmark.run_single(
            prompt=prompt,
            repetition=1,
        )  # Execute one non-streaming inference request

        results.append(result)  # Preserve the successful or failed observation

        print(json.dumps(result, indent=4, ensure_ascii=False, allow_nan=False))  # Display complete research measurements

        if result["success"]:  # Validate successful inference measurements

            metrics = result["metrics"]  # Extract normalized research metrics

            assert metrics["ttft_approximation_seconds"] is None  # Verify that unavailable TTFT is preserved

            assert metrics["client_first_text_seconds"] == metrics["total_latency_seconds"]  # Verify full-response availability timing

            assert metrics["chunk_count"] is None  # Verify that streaming-only metrics are unavailable

            assert metrics["total_latency_seconds"] >= 0  # Verify non-negative latency

            assert result["response"].strip()  # Verify that generated text exists

            print("[PASS] Non-streaming inference metrics verified.")  # Confirm successful validation

        else:
            print("[FAILED]", result["error_type"], result["error_message"])  # Display recorded inference failure

        if index < len(BENCHMARK_PROMPTS):  # Avoid unnecessary final cooldown
            await asyncio.sleep(config.cooldown_seconds)  # Apply the configured request interval

    successful = sum(result["success"] for result in results)  # Count successful observations

    failed = len(results) - successful  # Count failed observations

    print("\n===== VERIFICATION SUMMARY =====")  # Display the final verification heading

    print("Total observations:", len(results))  # Display the total request count

    print("Successful observations:", successful)  # Display successful inference count

    print("Failed observations:", failed)  # Display failed inference count

    print("Success rate:", round(successful / len(results) * 100, 2), "%")  # Display the observed success rate

    if failed:
        raise RuntimeError("One or more non-streaming requests failed.")  # Prevent an incorrect success declaration

    print("[PASS] Non-streaming research inference verified successfully.")  # Confirm completion


if __name__ == "__main__":
    asyncio.run(main())  # Execute the asynchronous verification workflow
