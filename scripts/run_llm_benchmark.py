
import asyncio  # Import asynchronous benchmark execution

import statistics  # Import standard statistical calculations

import time  # Import experiment runtime measurement

from benchmarks.benchmark_config import benchmark_config, BENCHMARK_PROMPTS  # Import the controlled research configuration

from benchmarks.llm_benchmark import LLMBenchmark  # Import the benchmark execution engine


async def main():  # Execute the initial controlled research experiment

    print("\n===== VOXEVAL AI LLM RESEARCH BENCHMARK =====")  # Display the research experiment heading

    print("Model:", benchmark_config.model)  # Display the selected language model

    print("Temperature:", benchmark_config.temperature)  # Display the controlled temperature

    print("Maximum tokens:", benchmark_config.max_tokens)  # Display the generation limit

    print("Repetitions:", benchmark_config.repetitions)  # Display the repeated experiment count

    print("Benchmark prompts:", len(BENCHMARK_PROMPTS))  # Display the benchmark dataset size

    started = time.perf_counter()  # Record the overall experiment start time

    benchmark = LLMBenchmark(
        benchmark_config
    )  # Initialize the controlled research engine

    results = await benchmark.run(
        BENCHMARK_PROMPTS
    )  # Execute all configured research experiments

    successful = [
        result for result in results if result["success"]
    ]  # Separate successful observations for latency analysis

    failed = [
        result for result in results if not result["success"]
    ]  # Preserve failed observations for reliability analysis

    elapsed = time.perf_counter() - started  # Calculate the complete experiment duration

    print("\n===== RESEARCH SUMMARY =====")  # Display the aggregate research summary

    print("Total experiments:", len(results))  # Display the number of recorded observations

    print("Successful experiments:", len(successful))  # Display successful inference count

    print("Failed experiments:", len(failed))  # Display failed inference count

    print(
        "Success rate:",
        round(len(successful) / len(results) * 100, 2),
        "%",
    )  # Calculate inference reliability

    print(
        "Experiment runtime:",
        round(elapsed, 4),
        "seconds",
    )  # Display complete benchmark runtime

    if not successful:  # Detect an unsuccessful benchmark dataset

        raise RuntimeError(
            "No successful benchmark observations."
        )  # Prevent invalid statistical calculations

    ttft_values = [
        result["metrics"]["ttft_approximation_seconds"]
        for result in successful
    ]  # Extract first-text latency observations

    latency_values = [
        result["metrics"]["total_latency_seconds"]
        for result in successful
    ]  # Extract total inference latency observations

    throughput_values = [
        result["metrics"]["tokens_per_second"]
        for result in successful
        if result["metrics"]["tokens_per_second"] is not None
    ]  # Extract available generation throughput measurements

    print(
        "Mean first-text latency:",
        round(statistics.mean(ttft_values), 4),
        "seconds",
    )  # Calculate average first-text latency

    print(
        "Median first-text latency:",
        round(statistics.median(ttft_values), 4),
        "seconds",
    )  # Calculate median first-text latency

    print(
        "Mean total latency:",
        round(statistics.mean(latency_values), 4),
        "seconds",
    )  # Calculate average inference duration

    print(
        "Minimum total latency:",
        round(min(latency_values), 4),
        "seconds",
    )  # Display the fastest successful inference

    print(
        "Maximum total latency:",
        round(max(latency_values), 4),
        "seconds",
    )  # Display the slowest successful inference

    if throughput_values:  # Verify availability of throughput measurements

        print(
            "Mean generation throughput:",
            round(statistics.mean(throughput_values), 4),
            "tokens/sec",
        )  # Calculate average generation throughput

    expected_runs = (
        len(BENCHMARK_PROMPTS) * benchmark_config.repetitions
    )  # Calculate the expected observation count

    assert len(results) == expected_runs  # Verify that every configured experiment was recorded

    if failed:  # Detect any unsuccessful recorded experiments

        raise RuntimeError(
            f"{len(failed)} benchmark experiments failed. Review the recorded errors."
        )  # Require investigation before approving the milestone

    print("\n[PASS] Controlled LLM benchmark completed successfully.")  # Confirm successful research execution


if __name__ == "__main__":  # Execute only when invoked directly

    asyncio.run(main())  # Start the asynchronous research benchmark
