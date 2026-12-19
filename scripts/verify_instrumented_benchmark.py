
import asyncio  # Import asynchronous execution
import hashlib  # Import research dataset integrity hashing
import json  # Import structured research data processing

from pathlib import Path  # Import filesystem path management
from datetime import datetime, timezone  # Import UTC timestamps

from benchmarks.context_benchmark import ContextBenchmark  # Import the existing context benchmark
from benchmarks.instrumented_context_benchmark import InstrumentedContextBenchmark  # Import monitoring integration


DATASET_ID = "7987df45-59da-44ab-8349-f849ee036278"  # Select the verified prepared context dataset

EXPECTED_SHA256 = "a4f925409f937329bb32bd433d47d19a467a4a62ee5782d667d4a52bdb12522a"  # Preserve the verified preparation checksum

DATASET_DIRECTORY = (
    Path("reports/generated/context_preparation")
    / DATASET_ID
)  # Locate the prepared context dataset


async def main():

    benchmark = ContextBenchmark()  # Initialize the existing context benchmark

    instrumented = InstrumentedContextBenchmark(
        benchmark=benchmark,
        interval_seconds=1.0,
    )  # Enable concurrent resource monitoring

    dataset = benchmark.load_prepared_dataset(
        DATASET_DIRECTORY
    )  # Load and validate the prepared research dataset

    if dataset["verified_sha256"] != EXPECTED_SHA256:

        raise ValueError("Preparation dataset checksum mismatch.")  # Reject unexpected research datasets

    prepared = [
        item
        for item in dataset["observations"]
        if item["repetition"] == 1
    ]  # Select the first complete randomized experimental block

    if len(prepared) != 5:

        raise ValueError("Expected five pilot observations.")  # Validate pilot experiment coverage

    print("\n===== VOXEVAL AI INSTRUMENTED CONTEXT PILOT =====")  # Display pilot experiment heading

    print("Experiment ID:", benchmark.experiment_id)  # Display pilot experiment identity

    print("Planned observations:", len(prepared))  # Display planned pilot observations

    await benchmark.warmup()  # Load and warm up the selected language model

    print("[PASS] Model warm-up completed.")  # Confirm model initialization

    observations = []  # Initialize combined research observations

    for index, item in enumerate(prepared, start=1):

        print(
            f"\n[{index}/{len(prepared)}]",
            "Target:", item["target_tokens"],
        )  # Display the current context condition

        result = await instrumented.run_single(
            item
        )  # Execute context inference with concurrent monitoring

        observations.append(result)  # Preserve the combined research observation

        resources = result["resource_monitoring"]  # Retrieve monitoring results

        summary = resources["summary"]  # Retrieve resource statistics

        metrics = result.get("metrics") or {}  # Retrieve available inference metrics

        print("Inference success:", result["success"])  # Display inference execution status

        print("Inference eligible:", result["eligible_for_analysis"])  # Display inference eligibility

        print(
            "Resource eligible:",
            resources["eligible_for_resource_analysis"],
        )  # Display resource analysis eligibility

        print("TTFT:", metrics.get("ttft_approximation_seconds"))  # Display first-text latency

        print("Total latency:", metrics.get("total_latency_seconds"))  # Display total inference latency

        print("Resource samples:", summary["sample_count"])  # Display collected resource sample count

        print(
            "Mean system CPU:",
            summary["system_cpu_percent"]["mean"],
        )  # Display average system CPU utilization

        print(
            "Peak system RAM:",
            summary["system_memory_percent"]["maximum"],
        )  # Display peak sampled memory utilization

        print(
            "Mean Ollama CPU:",
            summary["ollama_cpu_percent_normalized"]["mean"],
        )  # Display normalized Ollama CPU utilization

        print(
            "Peak Ollama RSS MiB:",
            summary["ollama_rss_mib"]["maximum"],
        )  # Display peak sampled aggregate Ollama RSS

        print(
            "Monitoring errors:",
            summary["monitoring_errors"],
        )  # Display resource collection failures

        if index < len(prepared):

            await asyncio.sleep(
                benchmark.config.cooldown_seconds
            )  # Preserve the configured experiment cooldown

    successful = sum(
        item["success"] is True
        for item in observations
    )  # Count successful inference observations

    inference_eligible = sum(
        item["eligible_for_analysis"] is True
        for item in observations
    )  # Count eligible inference observations

    resource_eligible = sum(
        item["resource_monitoring"]["eligible_for_resource_analysis"] is True
        for item in observations
    )  # Count observations with sufficient resource coverage

    total_samples = sum(
        item["resource_monitoring"]["summary"]["sample_count"]
        for item in observations
    )  # Count all collected resource snapshots

    monitoring_errors = sum(
        len(item["resource_monitoring"]["summary"]["monitoring_errors"])
        for item in observations
    )  # Count resource collection failures

    process_cpu_samples = sum(
        item["resource_monitoring"]["summary"]["ollama_cpu_percent_normalized"]["count"]
        for item in observations
    )  # Count valid Ollama CPU measurements

    pilot_passed = (
        successful == len(prepared)
        and inference_eligible == len(prepared)
        and resource_eligible >= 1
        and monitoring_errors == 0
        and process_cpu_samples >= 1
    )  # Verify basic inference and resource monitoring integration

    output = {
        "schema_version": "1.0",
        "experiment_id": benchmark.experiment_id,
        "data_source": "instrumented_context_pilot",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "preparation_dataset_id": DATASET_ID,
        "preparation_sha256": EXPECTED_SHA256,
        "sampling_interval_seconds": 1.0,
        "planned_observations": len(prepared),
        "successful_observations": successful,
        "inference_eligible_observations": inference_eligible,
        "resource_eligible_observations": resource_eligible,
        "total_resource_samples": total_samples,
        "monitoring_errors": monitoring_errors,
        "valid_process_cpu_samples": process_cpu_samples,
        "pilot_passed": pilot_passed,
        "observations": observations,
    }  # Construct the independent pilot research dataset

    directory = (
        Path("reports/generated/instrumented_context_pilot")
        / benchmark.experiment_id
    )  # Define the pilot output directory

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create a unique pilot experiment directory

    output_path = directory / "pilot.json"  # Define the pilot research dataset path

    output_path.write_text(
        json.dumps(
            output,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Save the combined inference and resource dataset

    checksum = hashlib.sha256(
        output_path.read_bytes()
    ).hexdigest()  # Calculate the pilot dataset checksum

    (directory / "sha256.txt").write_text(
        checksum,
        encoding="utf-8",
    )  # Preserve the pilot dataset checksum

    print("\n===== INSTRUMENTED PILOT SUMMARY =====")  # Display the final pilot summary

    print("Experiment ID:", benchmark.experiment_id)  # Display experiment identity

    print("Successful observations:", successful)  # Display successful inference count

    print("Inference eligible:", inference_eligible)  # Display eligible inference count

    print("Resource eligible:", resource_eligible)  # Display eligible resource count

    print("Total resource samples:", total_samples)  # Display resource snapshot count

    print("Monitoring errors:", monitoring_errors)  # Display resource monitoring failure count

    print("Valid process CPU samples:", process_cpu_samples)  # Display process monitoring coverage

    print("SHA-256:", checksum)  # Display pilot dataset checksum

    print("Output:", output_path.resolve())  # Display the pilot dataset location

    if not pilot_passed:

        raise RuntimeError("Instrumented pilot verification failed.")  # Reject unsuccessful pilot integration

    print("[PASS] Instrumented context benchmark pilot completed.")  # Confirm successful integration


if __name__ == "__main__":

    asyncio.run(main())  # Execute the asynchronous pilot experiment
