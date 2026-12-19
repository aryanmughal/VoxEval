
import hashlib  # Import dataset integrity hashing
import json  # Import structured research data processing

from datetime import datetime, timezone  # Import UTC timestamps
from pathlib import Path  # Import filesystem path management
from uuid import uuid4  # Import unique analysis identifiers

from benchmarks.context_analysis import context_analysis  # Import the statistical analysis engine


EXPERIMENT_ID = "82e34d23-7ec5-4805-a085-610a1fefa141"  # Select the completed research experiment

EXPECTED_SHA256 = "4b5490fcf06aaca5419da4ba72226309a0927d88132df79995c7be975e3232af"  # Preserve the verified benchmark checksum

SOURCE_DIRECTORY = (
    Path("reports/generated/context_benchmark")
    / EXPERIMENT_ID
)  # Locate the verified benchmark dataset


def main():

    raw = (
        SOURCE_DIRECTORY / "benchmark.json"
    ).read_bytes()  # Read the original benchmark dataset

    checksum = hashlib.sha256(raw).hexdigest()  # Calculate the actual source checksum

    if checksum != EXPECTED_SHA256:
        raise ValueError("Benchmark checksum mismatch.")  # Reject modified benchmark data

    source = json.loads(raw)  # Parse the verified benchmark dataset

    if source["experiment_id"] != EXPERIMENT_ID:
        raise ValueError("Experiment identity mismatch.")  # Verify research provenance

    if source["experiment_status"] != "completed":
        raise ValueError("Benchmark is incomplete.")  # Reject incomplete benchmark data

    configuration = source["metadata"]["configuration"][
        "context_configuration"
    ]  # Retrieve the original experimental configuration

    targets = configuration[
        "target_context_tokens"
    ]  # Retrieve the planned context levels

    repetitions = configuration[
        "repetitions"
    ]  # Retrieve the planned repetition count

    result = context_analysis.analyze(
        observations=source["observations"],
        targets=targets,
        repetitions=repetitions,
    )  # Calculate statistical research results

    analysis_id = str(uuid4())  # Create an independent analysis identifier

    result["analysis_id"] = analysis_id  # Preserve analysis identity

    result["source_sha256"] = checksum  # Preserve source dataset integrity

    result["created_at_utc"] = datetime.now(
        timezone.utc
    ).isoformat()  # Preserve analysis creation time

    result["limitations"] = [
        "Prompt caching was not controlled.",
        "Operating system caching was not controlled.",
        "Only five experimental blocks were available.",
        "Pooled correlations and regression are descriptive.",
        "Friedman p-values use an asymptotic approximation.",
        "Generation throughput is based on very short outputs.",
        "Answer accuracy represents a single fixed-answer task.",
    ]  # Preserve research interpretation limitations

    print("\n===== VOXEVAL AI CONTEXT STATISTICAL ANALYSIS =====")  # Display analysis heading

    print("Experiment ID:", EXPERIMENT_ID)  # Display source experiment identity

    print("Analysis ID:", analysis_id)  # Display statistical analysis identity

    print("Observations:", result["observation_count"])  # Display analyzed observation count

    print("Source checksum verified:", True)  # Confirm source integrity

    for metric, analysis in result["metrics"].items():

        print(f"\n===== {metric.upper()} =====")  # Display the current performance metric

        for target, group in analysis["groups"].items():

            summary = group["statistics"]  # Retrieve grouped descriptive statistics

            if summary is not None:

                print(
                    "Target:", target,
                    "| N:", group["valid_observations"],
                    "| Mean:", round(summary["mean"], 4),
                    "| Median:", round(summary["median"], 4),
                    "| Min:", round(summary["minimum"], 4),
                    "| Max:", round(summary["maximum"], 4),
                )  # Display grouped descriptive results

        association = analysis["association"]  # Retrieve exploratory association results

        print(
            "Pearson r:",
            association["pearson_r"],
        )  # Display linear association

        print(
            "Spearman rho:",
            association["spearman_rho"],
        )  # Display rank association

        print(
            "Regression slope per 1000 tokens:",
            association["regression_slope_per_1000_tokens"],
        )  # Display descriptive latency growth

        print(
            "R-squared:",
            association["r_squared"],
        )  # Display descriptive regression fit

        test = analysis["repeated_block_test"]  # Retrieve the primary statistical comparison

        if test is not None:

            print("Complete blocks:", test["block_count"])  # Display matched block coverage

            print("Friedman statistic:", test["statistic"])  # Display the repeated-block test statistic

            print("Raw p-value:", test["p_value"])  # Display unadjusted significance

            print("Holm-adjusted p-value:", test["holm_adjusted_p_value"])  # Display corrected significance

            print("Kendall's W:", test["kendalls_w"])  # Display repeated-block effect size

            print("Significant after Holm:", test["significant_after_holm"])  # Display corrected test result

        print("Leave-one-block-out sensitivity:")  # Display sensitivity analysis heading

        for sensitivity in analysis["sensitivity"]:

            print(
                "Excluded block:",
                sensitivity["excluded_repetition"],
                "| Largest/smallest ratio:",
                sensitivity["largest_to_smallest_ratio"],
            )  # Display result sensitivity across excluded blocks

    print("\n===== FIXED-TASK ANSWER ACCURACY =====")  # Display accuracy heading

    for target, accuracy in result["answer_accuracy"].items():

        print(
            "Target:", target,
            "| Correct:", accuracy["correct_answers"],
            "| Assessed:", accuracy["assessed_answers"],
            "| Accuracy:", accuracy["accuracy_percent"],
        )  # Display accuracy for every context level

    directory = (
        Path("reports/generated/context_analysis")
        / analysis_id
    )  # Define the independent statistical analysis directory

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create a unique analysis output directory

    output_path = directory / "analysis.json"  # Define the statistical dataset filename

    output_path.write_text(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Save the complete statistical research dataset

    analysis_checksum = hashlib.sha256(
        output_path.read_bytes()
    ).hexdigest()  # Calculate the statistical dataset checksum

    (directory / "sha256.txt").write_text(
        analysis_checksum,
        encoding="utf-8",
    )  # Preserve analysis dataset integrity

    print("\n===== STATISTICAL ANALYSIS SUMMARY =====")  # Display final analysis summary

    print("Analysis ID:", analysis_id)  # Display statistical analysis identity

    print("Analyzed observations:", result["observation_count"])  # Display total analyzed observations

    print("Primary comparisons:", len(result["primary_metrics"]))  # Display planned hypothesis test count

    print("Multiple testing correction:", result["multiple_testing_method"])  # Display correction method

    print("SHA-256:", analysis_checksum)  # Display analysis checksum

    print("Output:", output_path.resolve())  # Display saved statistical dataset location

    print("[PASS] Context statistical analysis completed.")  # Confirm successful analysis


if __name__ == "__main__":

    main()  # Execute statistical analysis without additional inference
