
import asyncio  # Import asynchronous execution
import hashlib  # Import dataset integrity hashing
import json  # Import structured JSON processing

from datetime import datetime, timezone  # Import UTC timestamp support
from pathlib import Path  # Import filesystem path management
from uuid import uuid4  # Import unique dataset identifiers

from benchmarks.context_config import context_config  # Import research configuration
from benchmarks.context_generator import context_generator  # Import controlled context generation
from benchmarks.context_calibration import context_calibration  # Import live token calibration


SOURCE_ID = "5263cef8-f69b-47f8-a5dc-1af5f66bc3a1"  # Identify the verified calibration dataset

SOURCE_PATH = (
    Path("reports/generated/calibration")
    / SOURCE_ID
    / "calibration.json"
)  # Locate the original calibration dataset


async def main():

    source_bytes = SOURCE_PATH.read_bytes()  # Read the original calibration dataset

    source = json.loads(source_bytes)  # Parse the original calibration results

    assert source["experiment_id"] == SOURCE_ID  # Verify source dataset identity

    assert source["configuration"] == context_config.model_dump(
        mode="json"
    )  # Verify configuration compatibility

    reference = {
        record["target_tokens"]: record
        for record in source["results"]
        if record["success"] is True
    }  # Index previously successful calibration records

    assert set(reference) == set(
        context_config.target_context_tokens
    )  # Verify all required reference levels

    schedule = context_generator.build_schedule()  # Retrieve the randomized experimental schedule

    dataset_id = str(uuid4())  # Create a unique preparation dataset identifier

    observations = []  # Initialize prepared context records

    print("\n===== VOXEVAL AI MULTI-SEED CONTEXT PREPARATION =====")  # Display preparation heading

    for index, item in enumerate(schedule, start=1):

        target = item["target_tokens"]  # Retrieve the planned context target

        seed = item["seed"]  # Retrieve the experimental generation seed

        original = reference[target]  # Retrieve the corresponding reference calibration

        budget = original["candidate"][
            "background_character_budget"
        ]  # Retrieve the verified starting character budget

        print(
            f"\n[{index}/{len(schedule)}]",
            "Target:", target,
            "| Seed:", seed,
            "| Starting budget:", budget,
        )  # Display the current preparation progress

        try:

            if seed == original["candidate"]["seed"]:

                regenerated = context_generator.generate(
                    target,
                    seed=seed,
                    character_budget=budget,
                )  # Reconstruct the original calibrated context

                assert regenerated["messages"] == original[
                    "candidate"
                ]["messages"]  # Verify exact message reproducibility

                assert regenerated["context_hash"] == original[
                    "candidate"
                ]["context_hash"]  # Verify the original prompt checksum

                actual = original["candidate"]["actual_prompt_tokens"]  # Retrieve the original reported count

                lower, upper = context_calibration.token_bounds(
                    target
                )  # Retrieve current calibration boundaries

                assert lower <= actual <= upper  # Verify original calibration remains within tolerance

                result = original  # Reuse the previously verified calibration

                preparation_mode = "reused_reference"  # Record calibration provenance

            else:

                result = await context_calibration.calibrate(
                    target_tokens=target,
                    seed=seed,
                    initial_character_budget=budget,
                )  # Validate the new seed using the verified starting budget

                preparation_mode = "live_calibration"  # Record new live calibration

        except Exception as exc:

            result = {
                "success": False,
                "candidate": None,
                "history": [],
                "attempt_count": None,
                "failure_reason": str(exc),
            }  # Preserve preparation failures

            preparation_mode = "preparation_error"  # Identify the unsuccessful preparation

        record = {
            **item,
            "dataset_id": dataset_id,
            "observation_number": index,
            "preparation_mode": preparation_mode,
            "calibration": result,
        }  # Preserve schedule identity and calibration results

        observations.append(record)  # Store the prepared context observation

        candidate = result.get("candidate")  # Retrieve the selected candidate

        print("Success:", result["success"])  # Display preparation status

        print("Attempts:", result.get("attempt_count"))  # Display calibration attempts

        if candidate is not None:

            print(
                "Reported tokens:",
                candidate["actual_prompt_tokens"],
            )  # Display the reported token count

        if not result["success"]:

            print(
                "Failure:",
                result.get("failure_reason"),
            )  # Display unsuccessful preparation details

        await asyncio.sleep(
            context_config.cooldown_seconds
        )  # Allow a short interval between preparations

    successful = sum(
        record["calibration"]["success"] is True
        for record in observations
    )  # Count successfully prepared observations

    reused = sum(
        record["preparation_mode"] == "reused_reference"
        for record in observations
    )  # Count reused reference calibrations

    live = sum(
        record["preparation_mode"] == "live_calibration"
        for record in observations
    )  # Count newly calibrated observations

    directory = (
        Path("reports/generated/context_preparation")
        / dataset_id
    )  # Define the prepared context dataset directory

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create a unique output directory

    output = {
        "schema_version": "1.0",
        "dataset_id": dataset_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_calibration_id": SOURCE_ID,
        "source_calibration_sha256": hashlib.sha256(
            source_bytes
        ).hexdigest(),
        "configuration": context_config.model_dump(mode="json"),
        "planned_observations": len(schedule),
        "successful_observations": successful,
        "reused_observations": reused,
        "live_calibration_observations": live,
        "dataset_status": (
            "completed"
            if successful == len(schedule)
            else "incomplete"
        ),
        "observations": observations,
    }  # Assemble the complete prepared context dataset

    output_path = directory / "prepared_contexts.json"  # Define the dataset filename

    output_path.write_text(
        json.dumps(
            output,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Save prepared contexts and research provenance

    checksum = hashlib.sha256(
        output_path.read_bytes()
    ).hexdigest()  # Calculate the prepared dataset checksum

    (directory / "sha256.txt").write_text(
        checksum,
        encoding="utf-8",
    )  # Preserve the dataset integrity checksum

    print("\n===== CONTEXT PREPARATION SUMMARY =====")  # Display preparation summary

    print("Dataset ID:", dataset_id)  # Display dataset identity

    print("Planned observations:", len(schedule))  # Display planned observation count

    print("Successful observations:", successful)  # Display successful observation count

    print("Reused observations:", reused)  # Display reused reference observations

    print("Live calibration observations:", live)  # Display newly calibrated observations

    print("SHA-256:", checksum)  # Display dataset checksum

    print("Output:", output_path.resolve())  # Display the prepared dataset location

    if successful != len(schedule):

        raise RuntimeError(
            "Context preparation is incomplete."
        )  # Prevent incomplete preparation from entering the benchmark

    print(
        "[PASS] Multi-seed context preparation completed."
    )  # Confirm successful preparation


if __name__ == "__main__":

    asyncio.run(main())  # Execute asynchronous context preparation
