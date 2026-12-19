
import hashlib  # Import research dataset integrity hashing
import json  # Import structured JSON processing

from pathlib import Path  # Import filesystem path management
from statistics import mean  # Import arithmetic mean calculation
from time import sleep, perf_counter  # Import diagnostic timing
from uuid import uuid4  # Import unique diagnostic identifiers

from benchmarks.resource_monitor import ResourceMonitor  # Import the monitoring foundation


SAMPLE_INTERVAL_SECONDS = 0.5  # Define the diagnostic sampling interval

SAMPLE_COUNT = 10  # Define the number of resource snapshots


def main():

    diagnostic_id = str(uuid4())  # Create a unique diagnostic identifier

    monitor = ResourceMonitor()  # Initialize the resource monitoring foundation

    hardware = monitor.get_hardware_info()  # Collect hardware configuration

    print("\n===== VOXEVAL AI HARDWARE DIAGNOSTICS =====")  # Display diagnostic heading

    print(
        json.dumps(
            hardware,
            indent=4,
            allow_nan=False,
        )
    )  # Display static hardware information

    monitor.prime_cpu()  # Initialize CPU utilization measurement

    samples = []  # Initialize resource snapshot storage

    started = perf_counter()  # Record diagnostic experiment start time

    print("\n===== LIVE RESOURCE SNAPSHOTS =====")  # Display resource sampling heading

    for index in range(1, SAMPLE_COUNT + 1):

        sleep(SAMPLE_INTERVAL_SECONDS)  # Allow CPU utilization measurement to accumulate

        snapshot = monitor.capture_snapshot()  # Collect a live resource snapshot

        snapshot["sample_number"] = index  # Preserve sample identity

        samples.append(snapshot)  # Store the resource snapshot

        print(
            f"[{index}/{SAMPLE_COUNT}]",
            "| CPU:", snapshot["system_cpu_percent"], "%",
            "| RAM:", snapshot["memory_percent"], "%",
            "| Available RAM:", snapshot["memory_available_mib"], "MiB",
            "| Capture:", snapshot["capture_duration_seconds"], "s",
        )  # Display the current resource measurements

    runtime = perf_counter() - started  # Calculate diagnostic runtime

    summary = {
        "sample_count": len(samples),
        "mean_cpu_percent": mean(
            sample["system_cpu_percent"]
            for sample in samples
        ),
        "peak_sampled_cpu_percent": max(
            sample["system_cpu_percent"]
            for sample in samples
        ),
        "mean_memory_percent": mean(
            sample["memory_percent"]
            for sample in samples
        ),
        "peak_sampled_memory_percent": max(
            sample["memory_percent"]
            for sample in samples
        ),
        "minimum_available_memory_mib": min(
            sample["memory_available_mib"]
            for sample in samples
        ),
        "mean_capture_duration_seconds": mean(
            sample["capture_duration_seconds"]
            for sample in samples
        ),
        "total_capture_duration_seconds": sum(
            sample["capture_duration_seconds"]
            for sample in samples
        ),
        "runtime_seconds": round(runtime, 6),
    }  # Calculate preliminary diagnostic statistics

    summary["capture_time_fraction_percent"] = (
        summary["total_capture_duration_seconds"]
        / runtime * 100
    )  # Estimate the fraction of diagnostic time spent collecting snapshots

    output = {
        "schema_version": "1.0",
        "diagnostic_id": diagnostic_id,
        "data_source": "live_resource_diagnostic",
        "created_at_utc": monitor.utc_now(),
        "sampling_interval_seconds": SAMPLE_INTERVAL_SECONDS,
        "planned_samples": SAMPLE_COUNT,
        "hardware": hardware,
        "summary": summary,
        "samples": samples,
    }  # Construct the complete diagnostic research dataset

    directory = (
        Path("reports/generated/resource_diagnostics")
        / diagnostic_id
    )  # Define the diagnostic output directory

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create a unique diagnostic directory

    output_path = directory / "diagnostics.json"  # Define the diagnostic dataset filename

    output_path.write_text(
        json.dumps(
            output,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Save the complete resource diagnostic dataset

    checksum = hashlib.sha256(
        output_path.read_bytes()
    ).hexdigest()  # Calculate the diagnostic dataset checksum

    (directory / "sha256.txt").write_text(
        checksum,
        encoding="utf-8",
    )  # Preserve the diagnostic dataset checksum

    print("\n===== RESOURCE DIAGNOSTIC SUMMARY =====")  # Display diagnostic summary heading

    print("Diagnostic ID:", diagnostic_id)  # Display diagnostic identity

    print(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        )
    )  # Display diagnostic summary statistics

    print("SHA-256:", checksum)  # Display diagnostic dataset checksum

    print("Output:", output_path.resolve())  # Display the saved dataset location

    print(
        "[PASS] Resource monitoring diagnostics completed."
    )  # Confirm successful diagnostic completion


if __name__ == "__main__":

    main()  # Execute the live hardware monitoring diagnostic
