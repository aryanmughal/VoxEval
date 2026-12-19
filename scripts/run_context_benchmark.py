
import asyncio  # Import asynchronous execution
import hashlib  # Import dataset integrity hashing
import json  # Import structured JSON processing

from datetime import datetime, timezone  # Import UTC timestamps
from pathlib import Path  # Import filesystem path management
from time import perf_counter  # Import experiment timing
from uuid import uuid4  # Import unique observation identifiers

from benchmarks.context_benchmark import ContextBenchmark  # Import the verified benchmark engine
from benchmarks.research_metadata import research_metadata  # Import existing research metadata collection


DATASET_ID = "7987df45-59da-44ab-8349-f849ee036278"  # Select the verified preparation dataset

EXPECTED_SHA256 = "a4f925409f937329bb32bd433d47d19a467a4a62ee5782d667d4a52bdb12522a"  # Preserve the verified source checksum

DATASET_DIRECTORY = (
    Path("reports/generated/context_preparation")
    / DATASET_ID
)  # Locate the prepared context dataset


def utc_now():

    return datetime.now(timezone.utc).isoformat()  # Return the current UTC timestamp


def save_checkpoint(path: Path, data: dict):

    temporary = path.with_suffix(".tmp")  # Define a temporary checkpoint file

    temporary.write_text(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Write the complete checkpoint to a temporary file

    temporary.replace(path)  # Replace the previous checkpoint after successful writing


def summarize_observations(observations: list[dict]) -> dict:

    successful = sum(
        record.get("success") is True
        for record in observations
    )  # Count successful inference observations

    eligible = sum(
        record.get("eligible_for_analysis") is True
        for record in observations
    )  # Count eligible performance observations

    correct = sum(
        record.get("answer_correct") is True
        for record in observations
    )  # Count correct answers

    attempted = sum(
        record.get("request_attempted") is True
        for record in observations
    )  # Count submitted inference requests

    return {
        "recorded_observations": len(observations),
        "attempted_observations": attempted,
        "successful_observations": successful,
        "eligible_observations": eligible,
        "correct_answers": correct,
        "answer_accuracy_percent": (
            correct / successful * 100
            if successful
            else None
        ),
    }  # Return the experiment summary


def failed_observation(benchmark, prepared, exc):

    return {
        "experiment_id": benchmark.experiment_id,
        "run_id": str(uuid4()),
        "timestamp": utc_now(),
        "preparation_dataset_id": prepared["dataset_id"],
        "observation_number": prepared["observation_number"],
        "repetition": prepared["repetition"],
        "order_position": prepared["order_position"],
        "seed": prepared["seed"],
        "target_tokens": prepared["target_tokens"],
        "request_attempted": None,
        "success": False,
        "eligible_for_analysis": False,
        "answer_correct": None,
        "measured_prompt_tokens": None,
        "response": None,
        "metrics": None,
        "error_type": type(exc).__name__,
        "error_message": str(exc),
    }  # Preserve an unexpected observation failure


def print_observation(record: dict):

    print("Success:", record["success"])  # Display inference status

    print("Eligible:", record["eligible_for_analysis"])  # Display performance eligibility

    print("Measured tokens:", record.get("measured_prompt_tokens"))  # Display reported input tokens

    print("Answer:", record.get("response"))  # Display generated answer

    print("Answer correct:", record.get("answer_correct"))  # Display answer correctness

    metrics = record.get("metrics")  # Retrieve measured performance metrics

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
        )  # Display total response latency

        print(
            "Generated tokens:",
            metrics["generated_tokens"],
        )  # Display output token count

        print(
            "Tokens per second:",
            metrics["tokens_per_second"],
        )  # Display generation throughput

    if record.get("error_message"):

        print(
            "Error:",
            record["error_message"],
        )  # Display inference failure information


async def main():

    benchmark = ContextBenchmark()  # Initialize a new research experiment

    dataset = benchmark.load_prepared_dataset(
        DATASET_DIRECTORY
    )  # Load and validate all prepared contexts

    if dataset["verified_sha256"] != EXPECTED_SHA256:

        raise ValueError(
            "Dataset differs from the previously verified preparation."
        )  # Verify the dataset against its known checksum

    planned = dataset["observations"]  # Retrieve the randomized experiment schedule

    directory = (
        Path("reports/generated/context_benchmark")
        / benchmark.experiment_id
    )  # Define the independent benchmark directory

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create a unique experiment directory

    output_path = directory / "benchmark.json"  # Define the incremental checkpoint filename

    configuration = {
        "context_configuration": benchmark.config.model_dump(mode="json"),
        "streaming_policy": benchmark.streaming_policy.model_dump(mode="json"),
        "preparation_dataset_id": dataset["dataset_id"],
        "preparation_sha256": dataset["verified_sha256"],
        "execution_mode": "sequential_randomized_blocks",
        "prompt_cache_controlled": False,
        "os_cache_controlled": False,
        "resource_monitoring_enabled": False,
        "pilot_observations_included": False,
    }  # Preserve the complete experimental configuration

    metadata = research_metadata.collect(
        experiment_name=benchmark.config.experiment_name,
        model=benchmark.config.model,
        configuration=configuration,
    )  # Collect hardware and software provenance

    metadata["experiment_id"] = benchmark.experiment_id  # Synchronize experiment identity

    observations = []  # Initialize research observation storage

    output = {
        "schema_version": "1.0",
        "experiment_id": benchmark.experiment_id,
        "data_source": "live_context_benchmark",
        "experiment_status": "running",
        "started_at_utc": utc_now(),
        "finished_at_utc": None,
        "metadata": metadata,
        "planned_observations": len(planned),
        "warmup_completed": False,
        "summary": summarize_observations(observations),
        "observations": observations,
        "execution_error": None,
    }  # Initialize the complete research checkpoint

    started = perf_counter()  # Start complete experiment timing

    save_checkpoint(output_path, output)  # Preserve the initial experiment state

    print("\n===== VOXEVAL AI FULL CONTEXT BENCHMARK =====")  # Display experiment heading

    print("Experiment ID:", benchmark.experiment_id)  # Display experiment identity

    print("Preparation dataset:", dataset["dataset_id"])  # Display preparation provenance

    print("Verified checksum:", dataset["verified_sha256"])  # Display dataset integrity

    print("Planned observations:", len(planned))  # Display planned experiment size

    try:

        await benchmark.warmup()  # Execute excluded model warm-up

        output["warmup_completed"] = True  # Preserve successful warm-up status

        save_checkpoint(output_path, output)  # Save warm-up completion

        print("[PASS] Model warm-up completed.")  # Confirm model residency

        for index, prepared in enumerate(planned, start=1):

            print(
                f"\n[{index}/{len(planned)}]",
                "Repetition:", prepared["repetition"],
                "| Target:", prepared["target_tokens"],
                "| Seed:", prepared["seed"],
            )  # Display observation execution progress

            try:

                record = await benchmark.run_single(
                    prepared
                )  # Execute one controlled streaming observation

            except Exception as exc:

                record = failed_observation(
                    benchmark,
                    prepared,
                    exc,
                )  # Preserve unexpected observation failures

            observations.append(record)  # Store the completed observation

            output["summary"] = summarize_observations(
                observations
            )  # Update the experiment summary

            save_checkpoint(
                output_path,
                output,
            )  # Preserve completed observations immediately

            print_observation(record)  # Display individual inference measurements

            if index < len(planned):

                await asyncio.sleep(
                    benchmark.config.cooldown_seconds
                )  # Allow a controlled interval between observations

    except asyncio.CancelledError:

        output["execution_error"] = {
            "error_type": "CancelledError",
            "error_message": "Experiment interrupted.",
        }  # Preserve interruption information

        raise  # Allow asynchronous cancellation to propagate

    except Exception as exc:

        output["execution_error"] = {
            "error_type": type(exc).__name__,
            "error_message": str(exc),
        }  # Preserve experiment-level failures

    finally:

        output["finished_at_utc"] = utc_now()  # Preserve the experiment finish timestamp

        output["runtime_seconds"] = round(
            perf_counter() - started,
            4,
        )  # Calculate the complete experiment duration

        output["summary"] = summarize_observations(
            observations
        )  # Calculate the final experiment summary

        complete = (
            output["execution_error"] is None
            and output["warmup_completed"] is True
            and len(observations) == len(planned)
            and output["summary"]["eligible_observations"] == len(planned)
        )  # Verify complete experimental eligibility

        output["experiment_status"] = (
            "completed" if complete else "incomplete"
        )  # Preserve the final experiment status

        save_checkpoint(
            output_path,
            output,
        )  # Save the final research checkpoint

        checksum = hashlib.sha256(
            output_path.read_bytes()
        ).hexdigest()  # Calculate final dataset integrity checksum

        (directory / "sha256.txt").write_text(
            checksum,
            encoding="utf-8",
        )  # Preserve the final dataset checksum

        print("\n===== FULL CONTEXT BENCHMARK SUMMARY =====")  # Display the final research summary

        print("Experiment ID:", benchmark.experiment_id)  # Display experiment identity

        print("Status:", output["experiment_status"])  # Display final experiment status

        print("Runtime:", output["runtime_seconds"], "seconds")  # Display complete runtime

        print("Planned observations:", len(planned))  # Display planned observation count

        for key, value in output["summary"].items():

            print(f"{key}: {value}")  # Display final research observation counts

        print("SHA-256:", checksum)  # Display dataset integrity checksum

        print("Output:", output_path.resolve())  # Display saved research dataset location

    if output["experiment_status"] != "completed":

        raise RuntimeError(
            "Benchmark incomplete. Available observations have been preserved."
        )  # Prevent incomplete experiments from being accepted

    print(
        "[PASS] Full context length benchmark completed."
    )  # Confirm successful benchmark completion


if __name__ == "__main__":

    asyncio.run(main())  # Execute the full asynchronous research experiment
