
import asyncio  # Import asynchronous execution
import json  # Import structured research data serialization

from pathlib import Path  # Import filesystem path management

from benchmarks.context_benchmark import ContextBenchmark  # Import the context benchmark engine


DATASET_ID = "7987df45-59da-44ab-8349-f849ee036278"  # Select the verified preparation dataset

DATASET_DIRECTORY = (
    Path("reports/generated/context_preparation")
    / DATASET_ID
)  # Locate the exact prepared context dataset


async def main():

    benchmark = ContextBenchmark()  # Initialize an independent benchmark experiment

    dataset = benchmark.load_prepared_dataset(
        DATASET_DIRECTORY
    )  # Load and validate all prepared contexts

    print("\n===== VOXEVAL AI CONTEXT BENCHMARK PILOT =====")  # Display pilot experiment heading

    print("Experiment ID:", benchmark.experiment_id)  # Display experiment identity

    print("Preparation dataset:", dataset["dataset_id"])  # Display dataset provenance

    print("Verified checksum:", dataset["verified_sha256"])  # Display dataset integrity verification

    print("Validated contexts:", len(dataset["observations"]))  # Display verified context count

    await benchmark.warmup()  # Execute excluded warm-up inference

    print("[PASS] Model warm-up completed.")  # Confirm warm model availability

    pilot = [
        record
        for record in dataset["observations"]
        if record["repetition"] == 1
    ]  # Select the first randomized repetition block

    results = []  # Initialize pilot observation storage

    for index, prepared in enumerate(pilot, start=1):

        print(
            f"\n[{index}/{len(pilot)}]",
            "Target:",
            prepared["target_tokens"],
        )  # Display pilot execution progress

        result = await benchmark.run_single(
            prepared
        )  # Execute one controlled streaming inference

        results.append(result)  # Preserve the pilot observation

        print("Success:", result["success"])  # Display inference status

        print("Eligible:", result["eligible_for_analysis"])  # Display research eligibility

        print("Calibrated tokens:", result["calibrated_prompt_tokens"])  # Display historical calibration count

        print("Measured tokens:", result["measured_prompt_tokens"])  # Display measured inference count

        print("Within tolerance:", result["within_token_tolerance"])  # Display context validation

        print("Answer:", result["response"])  # Display generated answer

        print("Answer correct:", result["answer_correct"])  # Display fixed-task accuracy

        metrics = result["metrics"]  # Retrieve streaming performance measurements

        if metrics is not None:

            print(
                "TTFT:",
                metrics["ttft_approximation_seconds"],
                "seconds",
            )  # Display first-text latency

            print(
                "Prompt processing:",
                metrics["prompt_processing_seconds"],
                "seconds",
            )  # Display prompt processing duration

            print(
                "Total latency:",
                metrics["total_latency_seconds"],
                "seconds",
            )  # Display complete response latency

            print(
                "Generated tokens:",
                metrics["generated_tokens"],
            )  # Display output token count

            print(
                "Tokens per second:",
                metrics["tokens_per_second"],
            )  # Display generation throughput

        if result["error_message"]:

            print(
                "Error:",
                result["error_message"],
            )  # Display inference failure details

        await asyncio.sleep(
            benchmark.config.cooldown_seconds
        )  # Allow a short interval between observations

    directory = (
        Path("reports/generated/context_pilot")
        / benchmark.experiment_id
    )  # Define the independent pilot output directory

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create a unique pilot experiment directory

    successful = sum(
        record["success"] is True
        for record in results
    )  # Count successful inference observations

    eligible = sum(
        record["eligible_for_analysis"] is True
        for record in results
    )  # Count eligible performance observations

    correct = sum(
        record["answer_correct"] is True
        for record in results
    )  # Count correct answers

    output = {
        "experiment_id": benchmark.experiment_id,
        "data_source": "live_context_pilot",
        "preparation_dataset_id": dataset["dataset_id"],
        "preparation_sha256": dataset["verified_sha256"],
        "configuration": benchmark.config.model_dump(mode="json"),
        "planned_observations": len(pilot),
        "successful_observations": successful,
        "eligible_observations": eligible,
        "correct_answers": correct,
        "observations": results,
    }  # Assemble the pilot research dataset

    output_path = directory / "pilot.json"  # Define the pilot dataset filename

    output_path.write_text(
        json.dumps(
            output,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Save pilot results separately from the final benchmark

    print("\n===== CONTEXT BENCHMARK PILOT SUMMARY =====")  # Display final pilot summary

    print("Experiment ID:", benchmark.experiment_id)  # Display experiment identity

    print("Planned observations:", len(pilot))  # Display planned observation count

    print("Successful observations:", successful)  # Display successful inference count

    print("Eligible observations:", eligible)  # Display valid performance observation count

    print("Correct answers:", correct)  # Display correct answer count

    print("Output:", output_path.resolve())  # Display the saved pilot dataset

    if eligible != len(pilot):

        raise RuntimeError(
            "One or more pilot observations require investigation."
        )  # Prevent invalid pilot results from being accepted

    print(
        "[PASS] Context-aware streaming benchmark pilot completed."
    )  # Confirm successful pilot verification


if __name__ == "__main__":

    asyncio.run(main())  # Execute the asynchronous benchmark pilot
