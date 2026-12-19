
import asyncio  # Import asynchronous execution
import json  # Import structured JSON serialization
from datetime import datetime, timezone  # Import UTC timestamps
from pathlib import Path  # Import filesystem path management
from uuid import uuid4  # Import unique diagnostic identifiers

from benchmarks.context_config import context_config  # Import research configuration
from benchmarks.context_calibration import context_calibration  # Import the calibration engine

async def main():

    print("\n===== VOXEVAL AI LIVE CONTEXT CALIBRATION =====")  # Display verification heading

    experiment_id = str(uuid4())  # Create a unique calibration diagnostic identifier

    results = []  # Initialize calibration results

    for target in context_config.target_context_tokens:

        print(f"\n--- Target: {target} tokens ---")  # Display the current calibration level

        try:

            result = await context_calibration.calibrate(
                target,
                seed=context_config.random_seed,
            )  # Calibrate the generated context using live Ollama measurements

        except Exception as exc:

            result = {
                "success": False,
                "target_tokens": target,
                "failure_reason": str(exc),
                "candidate": None,
                "history": [],
                "attempt_count": None,
            }  # Preserve unexpected diagnostic failures

        results.append(result)  # Preserve the calibration result

        for record in result["history"]:

            print(
                "Attempt:", record["attempt"],
                "| Reported tokens:", record["reported_prompt_tokens"],
                "| Error:", round(record["percentage_error"], 2),
                "%",
            )  # Display each calibration measurement

        candidate = result["candidate"]  # Retrieve the selected candidate

        if candidate is not None:

            print("Estimated tokens:", candidate["estimated_tokens"])  # Display the approximate token count

            print("Reported tokens:", candidate["actual_prompt_tokens"])  # Display the measured token count

            print("Context hash:", candidate["context_hash"])  # Display the calibrated prompt identity

        print("Calibration success:", result["success"])  # Display calibration status

        if not result["success"]:

            print("Failure reason:", result["failure_reason"])  # Display the diagnostic failure

        await asyncio.sleep(context_config.cooldown_seconds)  # Allow a short delay between context levels

    successful = sum(result["success"] is True for result in results)  # Count successfully calibrated context levels

    directory = Path("reports/generated/calibration") / experiment_id  # Define the diagnostic output directory

    directory.mkdir(parents=True, exist_ok=False)  # Create an independent diagnostic directory

    output = {
        "experiment_id": experiment_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_source": "live_calibration_diagnostic",
        "configuration": context_config.model_dump(mode="json"),
        "maximum_attempts_per_level": context_calibration.max_attempts,
        "successful_levels": successful,
        "planned_levels": len(context_config.target_context_tokens),
        "results": results,
    }  # Preserve calibration configuration and individual results

    output_path = directory / "calibration.json"  # Define the diagnostic output file

    output_path.write_text(
        json.dumps(output, indent=4, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )  # Save the calibration diagnostic dataset

    print("\n===== CALIBRATION SUMMARY =====")  # Display the summary heading

    print("Diagnostic ID:", experiment_id)  # Display diagnostic provenance

    print("Successful levels:", successful)  # Display successful calibration count

    print("Planned levels:", len(context_config.target_context_tokens))  # Display planned calibration count

    print("Output file:", output_path.resolve())  # Display the saved diagnostic location

    if successful != len(context_config.target_context_tokens):

        raise RuntimeError("One or more context levels require calibration refinement.")  # Prevent incomplete calibration from being accepted

    print("[PASS] Live context calibration completed successfully.")  # Confirm successful calibration

if __name__ == "__main__":

    asyncio.run(main())  # Execute the asynchronous calibration diagnostic