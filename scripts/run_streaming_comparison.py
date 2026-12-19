
import asyncio  # Import asynchronous execution
import statistics  # Import descriptive statistical calculations
import time  # Import experiment runtime measurement
from benchmarks.comparison_analysis import comparison_analysis  # Import advanced comparative statistical analysis
from benchmarks.benchmark_config import BenchmarkConfig, BENCHMARK_PROMPTS  # Import standardized experiment settings
from benchmarks.comparison_research_pipeline import comparison_research_pipeline  # Import the controlled comparison engine

def matched_pairs(results: list[dict]) -> list[tuple[dict, dict]]:

    grouped = {}  # Initialize the matched observation collection

    for record in results:  # Inspect every recorded observation

        if not record["eligible_for_comparison"]:  # Exclude ineligible observations from paired analysis
            continue

        pair_number = record["pair_number"]  # Retrieve the matched pair identifier

        mode = record["inference_mode"]  # Retrieve the inference mode

        pair = grouped.setdefault(pair_number, {})  # Initialize the matched pair

        if mode in pair:  # Reject duplicate observations
            raise ValueError("Duplicate inference mode in experiment pair.")

        pair[mode] = record  # Store the eligible observation

    return [
        (pair["streaming"], pair["non_streaming"])
        for _, pair in sorted(grouped.items())
        if "streaming" in pair and "non_streaming" in pair
    ]  # Return only complete eligible experiment pairs

def compare_metric(pairs: list[tuple[dict, dict]], metric: str):

    values = []  # Initialize matched metric measurements

    for streaming, non_streaming in pairs:  # Inspect complete experiment pairs

        stream_value = streaming["metrics"].get(metric)  # Retrieve the streaming measurement

        non_stream_value = non_streaming["metrics"].get(metric)  # Retrieve the non-streaming measurement

        if stream_value is not None and non_stream_value is not None:  # Preserve only available matched measurements

            values.append((stream_value, non_stream_value))  # Store the matched measurements

    print(f"\n{metric}")  # Display the evaluated research metric

    if not values:  # Handle unavailable paired measurements

        print("No matched measurements available.")  # Report missing research data

        return None  # Avoid calculating statistics from empty data

    streaming_mean = statistics.mean(value[0] for value in values)  # Calculate streaming mean

    non_streaming_mean = statistics.mean(value[1] for value in values)  # Calculate non-streaming mean

    difference = non_streaming_mean - streaming_mean  # Calculate the signed mean difference

    print("Matched observations:", len(values))  # Display the valid pair count

    print(f"Streaming mean: {streaming_mean:.4f}")  # Display streaming measurements

    print(f"Non-streaming mean: {non_streaming_mean:.4f}")  # Display non-streaming measurements

    print(f"Non-streaming minus streaming: {difference:.4f}")  # Display the signed difference

    return streaming_mean, non_streaming_mean  # Return descriptive comparison results

async def main():

    config = BenchmarkConfig(
        experiment_name="VoxEval AI Streaming versus Non-Streaming",
        model="qwen2.5:3b",
        temperature=0.1,
        max_tokens=128,
        repetitions=5,
        warmup_runs=1,
        cooldown_seconds=1.0,
    )  # Configure the controlled experiment

    expected_pairs = len(BENCHMARK_PROMPTS) * config.repetitions  # Count planned pairs
    expected_observations = expected_pairs * 2  # Count planned observations
    experiment = await comparison_research_pipeline.run_comparison(config, BENCHMARK_PROMPTS)  # Execute and export before reporting
    results = experiment["observations"]  # Retrieve all planned observations
    elapsed = experiment["metadata"]["experiment_runtime_seconds"]  # Retrieve measured runtime
    print("Experiment ID:", experiment["experiment_id"])  # Display shared identity
    print("Dataset:", experiment["directory"])  # Display saved dataset location
    print("Integrity:", experiment["integrity"])  # Display checksum verification
    print("Status:", experiment["metadata"]["experiment_status"])  # Display completeness

    pairs = matched_pairs(results)  # Identify complete eligible experiment pairs

    attempted = sum(record["request_attempted"] is True for record in results)  # Count actual inference attempts

    successful = sum(record["success"] for record in results)  # Count successful inference responses

    eligible = sum(record["eligible_for_comparison"] for record in results)  # Count eligible research observations

    print("\n===== COMPARISON SUMMARY =====")  # Display the final experiment summary

    print("Planned observations:", expected_observations)  # Display planned observations

    print("Recorded observations:", experiment["statistics"]["recorded_observations"])  # Display actual recorded observations

    print("Attempted inference requests:", attempted)  # Display actual inference attempts

    print("Successful inference requests:", successful)  # Display successful inference requests

    print("Failed inference requests:", attempted - successful)  # Display failed inference attempts

    print("Eligible observations:", eligible)  # Display verified warm observations

    print("Complete eligible pairs:", len(pairs))  # Display matched experiment pairs

    print(f"Experiment runtime: {elapsed:.4f} seconds")  # Display experiment runtime

    first_text = compare_metric(pairs, "client_first_text_seconds")  # Compare first-text availability

    compare_metric(pairs, "total_latency_seconds")  # Compare total inference latency

    compare_metric(pairs, "server_total_duration_seconds")  # Compare server inference duration

    compare_metric(pairs, "model_load_time_seconds")  # Compare model loading duration

    compare_metric(pairs, "prompt_processing_seconds")  # Compare prompt processing duration

    compare_metric(pairs, "generation_time_seconds")  # Compare generation duration

    compare_metric(pairs, "tokens_per_second")  # Compare generation throughput

    compare_metric(pairs, "generated_tokens")  # Compare generated response lengths

    if first_text is not None:  # Verify that first-text measurements are available

        streaming_mean, non_streaming_mean = first_text  # Extract comparable latency means

        if non_streaming_mean > 0:  # Prevent division by zero

            reduction = (non_streaming_mean - streaming_mean) / non_streaming_mean * 100  # Calculate first-text latency reduction

            print(f"\nStreaming first-text latency reduction: {reduction:.2f}%")  # Display responsiveness improvement

        if streaming_mean > 0:  # Prevent division by zero

            ratio = non_streaming_mean / streaming_mean  # Calculate the first-text latency ratio

            print(f"First-text latency speedup: {ratio:.4f}x")  # Display the observed latency ratio

    comparison_analysis.print_report(experiment["statistics"])  # Display exported statistics
    if not experiment["success"]:
        raise RuntimeError("Incomplete experiment; dataset has been preserved.")  # Report failure after export
    print("\n[PASS] Controlled streaming comparison completed successfully.")  # Confirm successful experiment execution

if __name__ == "__main__":

    asyncio.run(main())  # Execute the asynchronous comparison workflow