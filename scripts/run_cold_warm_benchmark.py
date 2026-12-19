
import asyncio  # Import asynchronous execution

import statistics  # Import statistical calculations
import math  # Validate finite measurements

from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import validated research configuration

from benchmarks.research_pipeline import research_pipeline  # Import automatic research dataset integration


def calculate_mean(records: list[dict], metric: str):  # Calculate an available research metric mean

    values = [record["metrics"].get(metric) for record in records]  # Extract available measurements
    return statistics.mean(values) if values else None  # Return the mean for matched measurements


def matched_records(cold, warm, metric):  # Keep only pairs with valid measurements on both sides
    def valid(value):  # Check whether a measurement is finite and numeric
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)  # Reject invalid measurements

    pairs = [(a, b) for a, b in zip(cold, warm) if valid(a["metrics"].get(metric)) and valid(b["metrics"].get(metric))]  # Select complete metric pairs
    return [a for a, b in pairs], [b for a, b in pairs]  # Return aligned observations


def print_metric_comparison(
    cold: list[dict],
    warm: list[dict],
    metric: str,
    label: str,
    unit: str,
) -> None:  # Display a cold versus warm metric comparison

    cold, warm = matched_records(cold, warm, metric)  # Preserve metric-specific pairing
    cold_mean = calculate_mean(cold, metric)  # Calculate the cold condition mean

    warm_mean = calculate_mean(warm, metric)  # Calculate the warm condition mean

    print(f"\n{label}")  # Display the metric heading

    if cold_mean is None or warm_mean is None:  # Detect unavailable observations

        print("Metric unavailable.")  # Report missing measurements explicitly

        return  # Avoid invalid calculations

    print(f"Cold mean: {cold_mean:.4f} {unit}")  # Display the cold condition mean

    print(f"Warm mean: {warm_mean:.4f} {unit}")  # Display the warm condition mean

    print(
        f"Cold minus warm: {cold_mean - warm_mean:.4f} {unit}"
    )  # Display the absolute difference


async def main():  # Execute the complete cold versus warm research experiment

    config = BenchmarkConfig(
        experiment_name="VoxEval AI Cold versus Warm Benchmark",
        model="qwen2.5:3b",
        temperature=0.1,
        max_tokens=128,
        repetitions=5,
        warmup_runs=0,
        cooldown_seconds=1.0,
    )  # Define the controlled paired experiment configuration

    prompt = BenchmarkPrompt(
        prompt_id="CW001",
        category="factual",
        text="Explain artificial intelligence in two short sentences.",
    )  # Use the same standardized prompt for every request

    print("\n===== VOXEVAL AI COLD VS WARM BENCHMARK =====")  # Display the experiment heading

    print("Model:", config.model)  # Display the selected model

    print("Experiment pairs:", config.repetitions)  # Display the paired experiment count

    print("Expected observations:", config.repetitions * 2)  # Display the expected dataset size

    print("Prompt:", prompt.text)  # Display the standardized benchmark prompt

    experiment = await research_pipeline.run_cold_warm(
        config=config,
        prompt=prompt,
    )  # Execute the live benchmark and automatically export research datasets

    results = experiment["observations"]  # Retrieve the complete live research observations

    elapsed = experiment["metadata"]["experiment_runtime_seconds"]  # Retrieve the recorded experiment duration

    print("\n===== AUTOMATIC RESEARCH DATASET EXPORT =====")  # Display the dataset export heading

    print("Experiment ID:", experiment["experiment_id"])  # Display the unique experiment identifier

    print("Dataset location:", experiment["directory"])  # Display the generated research dataset location

    print("Model digest:", experiment["metadata"]["model_identity"]["digest"])  # Display the installed model digest

    print("Dataset integrity:", experiment["integrity"])  # Display the integrity verification result

    print("Experiment status:", experiment["metadata"]["experiment_status"])  # Display the experiment execution status

    for path in sorted(experiment["directory"].iterdir()):  # Inspect every generated research file

        print(path.name, "-", path.stat().st_size, "bytes")  # Display generated file names and sizes

    cold_by_pair = {
        record["pair_number"]: record
        for record in results
        if record["condition"] == "cold" and record["success"]
    }  # Index successful cold observations by experiment pair

    warm_by_pair = {
        record["pair_number"]: record
        for record in results
        if record["condition"] == "warm" and record["success"]
    }  # Index successful warm observations by experiment pair

    valid_pairs = sorted(
        cold_by_pair.keys() & warm_by_pair.keys()
    )  # Identify complete successful experiment pairs

    cold = [
        cold_by_pair[pair] for pair in valid_pairs
    ]  # Preserve matched cold observations

    warm = [
        warm_by_pair[pair] for pair in valid_pairs
    ]  # Preserve matched warm observations

    print("\n===== COLD VS WARM RESEARCH SUMMARY =====")  # Display the research summary heading

    print("Total recorded observations:", len(results))  # Display the recorded dataset size

    print("Successful cold observations:", len(cold_by_pair))  # Display successful cold requests

    print("Successful warm observations:", len(warm_by_pair))  # Display successful warm requests

    print("Complete successful pairs:", len(valid_pairs))  # Display valid paired comparisons

    print("Experiment runtime:", round(elapsed, 4), "seconds")  # Display the overall experiment duration

    if not valid_pairs:  # Detect the absence of valid comparisons

        raise RuntimeError(
            "No complete successful experiment pairs."
        )  # Prevent invalid statistical analysis

    metrics = [
        ("ttft_approximation_seconds", "First-text latency", "seconds"),
        ("total_latency_seconds", "Total inference latency", "seconds"),
        ("model_load_time_seconds", "Model loading time", "seconds"),
        ("prompt_processing_seconds", "Prompt processing time", "seconds"),
        ("generation_time_seconds", "Generation time", "seconds"),
        ("tokens_per_second", "Generation throughput", "tokens/sec"),
        ("generated_tokens", "Generated tokens", "tokens"),
    ]  # Define the research metrics to compare

    for metric, label, unit in metrics:  # Compare each research metric

        print_metric_comparison(
            cold, warm, metric, label, unit
        )  # Display the paired condition means

    ttft_cold, ttft_warm = matched_records(cold, warm, "ttft_approximation_seconds")  # Select valid first-text pairs
    cold_ttft = calculate_mean(
        ttft_cold, "ttft_approximation_seconds"
    )  # Calculate mean cold first-text latency

    warm_ttft = calculate_mean(
        ttft_warm, "ttft_approximation_seconds"
    )  # Calculate mean warm first-text latency

    if cold_ttft is not None and warm_ttft is not None:  # Verify latency measurements are available

        if cold_ttft > 0:  # Prevent division by zero

            reduction = (
                (cold_ttft - warm_ttft) / cold_ttft
            ) * 100  # Calculate the percentage latency reduction

            print(
                f"\nWarm first-text latency reduction: {reduction:.2f}%"
            )  # Display the observed percentage difference

        if warm_ttft > 0:  # Prevent division by zero

            speedup = cold_ttft / warm_ttft  # Calculate the first-text latency speedup ratio

            print(
                f"First-text latency speedup: {speedup:.4f}x"
            )  # Display the observed latency ratio

    print("\n===== INDIVIDUAL PAIRED DIFFERENCES =====")  # Display pair-level measurements

    for pair in [record["pair_number"] for record in ttft_cold]:  # Examine pairs with valid first-text measurements

        cold_value = cold_by_pair[pair]["metrics"]["ttft_approximation_seconds"]  # Extract cold first-text latency

        warm_value = warm_by_pair[pair]["metrics"]["ttft_approximation_seconds"]  # Extract warm first-text latency

        print(
            f"Pair {pair}: Cold={cold_value:.4f}s | "
            f"Warm={warm_value:.4f}s | "
            f"Difference={cold_value - warm_value:.4f}s"
        )  # Display the paired latency difference

    if not experiment["success"] or len(valid_pairs) != config.repetitions:  # Verify successful execution of every planned experiment pair

        raise RuntimeError(
            "One or more experiment pairs failed."
        )  # Require investigation before approving the milestone

    print(
        "\n[PASS] Cold versus warm benchmark completed successfully."
    )  # Confirm successful research execution


if __name__ == "__main__":  # Execute only when invoked directly

    asyncio.run(main())  # Start the asynchronous paired benchmark
