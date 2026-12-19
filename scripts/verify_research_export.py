
import json  # Import structured output formatting

from benchmarks.research_metadata import research_metadata  # Import metadata collection
from benchmarks.research_exporter import research_exporter  # Import dataset export services
from benchmarks.statistical_analysis import statistical_analysis  # Import statistical analysis services

from scripts.verify_statistical_analysis import (
    COLD_TTFT,
    WARM_TTFT,
    COLD_TOTAL_LATENCY,
    WARM_TOTAL_LATENCY,
)  # Import actual previously recorded experimental measurements


def main():  # Execute the research dataset verification

    configuration = {
        "temperature": 0.1,
        "max_tokens": 128,
        "experiment_pairs": 5,
        "prompt": "Explain artificial intelligence in two short sentences.",
        "design": "paired_cold_warm",
        "data_source": "historical_G_B_terminal_measurements",
        "original_experiment_timestamp": None,
        "metadata_collection": "current_export_environment",
    }  # Preserve the known historical experimental configuration

    metadata = research_metadata.collect(
        experiment_name="VoxEval AI Historical Cold Warm Research",
        model="qwen2.5:3b",
        configuration=configuration,
    )  # Collect current export environment metadata

    observations = []  # Initialize the research observation collection

    for index in range(len(COLD_TTFT)):  # Process every historical experiment pair

        observations.append({
            "pair_number": index + 1,
            "condition": "cold",
            "success": True,
            "model": "qwen2.5:3b",
            "metrics": {
                "ttft_approximation_seconds": COLD_TTFT[index],
                "total_latency_seconds": COLD_TOTAL_LATENCY[index],
            },
        })  # Preserve the actual cold inference observation

        observations.append({
            "pair_number": index + 1,
            "condition": "warm",
            "success": True,
            "model": "qwen2.5:3b",
            "metrics": {
                "ttft_approximation_seconds": WARM_TTFT[index],
                "total_latency_seconds": WARM_TOTAL_LATENCY[index],
            },
        })  # Preserve the actual warm inference observation

    statistics = {
        "first_text_latency": statistical_analysis.compare_paired(
            COLD_TTFT,
            WARM_TTFT,
        ),
        "total_latency": statistical_analysis.compare_paired(
            COLD_TOTAL_LATENCY,
            WARM_TOTAL_LATENCY,
        ),
    }  # Calculate statistical summaries from actual observations

    directory = research_exporter.export(
        metadata=metadata,
        observations=observations,
        statistics=statistics,
    )  # Generate the complete research dataset

    integrity = research_exporter.verify_export(
        directory
    )  # Verify every generated research file

    print("\n===== VOXEVAL AI RESEARCH DATASET EXPORT =====")  # Display the research export heading

    print("Experiment ID:", metadata["experiment_id"])  # Display the unique experiment identifier

    print("Dataset location:", directory)  # Display the generated dataset location

    print("Observations:", len(observations))  # Display the number of historical observations

    print("\n===== HARDWARE METADATA =====")  # Display hardware information

    print(json.dumps(metadata["hardware"], indent=4))  # Display collected hardware metadata

    print("\n===== GENERATED RESEARCH FILES =====")  # Display the generated dataset files

    for path in sorted(directory.iterdir()):  # Inspect every generated research file

        print(path.name, "-", path.stat().st_size, "bytes")  # Display the generated file and size

    print("\nDataset integrity:", integrity)  # Display the checksum verification result

    assert len(observations) == 10  # Verify all ten historical observations were exported

    assert integrity is True  # Verify the completed research dataset integrity

    print("\n[PASS] Research dataset export verified.")  # Confirm successful dataset generation


if __name__ == "__main__":  # Execute only when invoked directly

    main()  # Start research dataset verification
