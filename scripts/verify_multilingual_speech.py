
import json  # Import JSON research result storage
import hashlib  # Import audio and dataset checksum generation

from pathlib import Path  # Import filesystem path management
from datetime import datetime, timezone  # Import UTC timestamps
from uuid import uuid4  # Import unique experiment identifiers
from time import perf_counter  # Import request timing

import httpx  # Import HTTP API communication


BASE_URL = "http://127.0.0.1:8157"  # Define the local backend URL

PROJECT_ROOT = Path(__file__).resolve().parents[1]  # Locate the project root

AUDIO_DIRECTORY = (
    PROJECT_ROOT / "datasets/audio_samples"
)  # Locate the multilingual audio samples


SAMPLES = [
    {
        "filename": "english_human.m4a",
        "expected_language": "en",
        "forced_language": "en",
        "reference": "What is artificial intelligence?",
    },
    {
        "filename": "hindi_human.m4a",
        "expected_language": "hi",
        "forced_language": "hi",
        "reference": "कृत्रिम बुद्धिमत्ता क्या है?",
    },
    {
        "filename": "urdu_human.m4a",
        "expected_language": "ur",
        "forced_language": "ur",
        "reference": "مصنوعی ذہانت کیا ہے؟",
    },
    {
        "filename": "hinglish_human.m4a",
        "expected_language": "mixed",
        "forced_language": "hi",
        "reference": "Machine learning कैसे काम करती है?",
    },
]  # Define the controlled multilingual speech samples


def run_transcription(client, sample, condition):

    path = AUDIO_DIRECTORY / sample["filename"]  # Locate the selected recording

    language = (
        "auto"
        if condition == "automatic"
        else sample["forced_language"]
    )  # Select the language detection condition

    record = {
        "run_id": str(uuid4()),
        "filename": sample["filename"],
        "reference": sample["reference"],
        "expected_language": sample["expected_language"],
        "condition": condition,
        "requested_language": language,
        "success": False,
    }  # Initialize the research observation

    started = perf_counter()  # Record HTTP request start time

    try:

        if not path.is_file():

            raise FileNotFoundError(
                str(path)
            )  # Reject missing audio samples

        record["audio_sha256"] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()  # Preserve the source audio identity

        with path.open("rb") as audio:

            response = client.post(
                f"{BASE_URL}/api/v1/speech/transcribe",
                files={
                    "file": (
                        path.name,
                        audio,
                        "audio/mp4",
                    )
                },
                data={
                    "language": language,
                    "word_timestamps": "true",
                },
            )  # Upload audio to the speech recognition API

        response.raise_for_status()  # Reject unsuccessful HTTP responses

        result = response.json()  # Decode the UTF-8 JSON response directly

        record.update({
            "success": result["success"],
            "speech_detected": result["speech_detected"],
            "detected_language": result["language"],
            "language_probability": result["language_probability"],
            "transcript": result["transcript"],
            "metrics": result["metrics"],
            "response": result,
        })  # Preserve the original speech recognition evidence

        if (
            condition == "automatic"
            and sample["expected_language"] != "mixed"
        ):

            record["language_detection_correct"] = (
                result["language"] == sample["expected_language"]
            )  # Evaluate automatic language classification

        else:

            record["language_detection_correct"] = None  # Exclude forced and mixed-language conditions

    except Exception as exc:

        record["error_type"] = type(exc).__name__  # Preserve the failure category

        record["error_message"] = str(exc)  # Preserve the failure description

    record["client_elapsed_seconds"] = (
        perf_counter() - started
    )  # Calculate client-observed processing duration

    return record  # Return the complete research observation


def main():

    experiment_id = str(uuid4())  # Generate a unique experiment identifier

    observations = []  # Initialize the research dataset

    with httpx.Client(timeout=330.0) as client:

        for sample in SAMPLES:

            for condition in ("automatic", "forced"):

                result = run_transcription(
                    client,
                    sample,
                    condition,
                )  # Execute the selected experimental condition

                observations.append(result)  # Preserve successful and failed observations

                print("\n" + "=" * 60)

                print("File:", result["filename"])

                print("Condition:", result["condition"])

                print("Requested language:", result["requested_language"])

                print("Success:", result["success"])

                if result["success"]:

                    print("Detected language:", result["detected_language"])

                    print("Language probability:", result["language_probability"])

                    print("Reference:", result["reference"])

                    print("Transcript:", result["transcript"])

                    print("RTF:", result["metrics"]["real_time_factor"])

                else:

                    print("Error:", result.get("error_message"))

    successful = sum(
        item["success"] is True
        for item in observations
    )  # Count successful API observations

    speech_detected = sum(
        item.get("speech_detected") is True
        for item in observations
    )  # Count observations containing recognized speech

    output = {
        "schema_version": "1.0",
        "experiment_id": experiment_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment_type": "multilingual_speech_pilot",
        "planned_observations": len(SAMPLES) * 2,
        "successful_observations": successful,
        "speech_detected_observations": speech_detected,
        "observations": observations,
        "limitations": [
            "Only one recording per language condition.",
            "Automatic mode always precedes forced mode.",
            "No controlled accent or noise variation.",
            "Forced language probability is not automatic detection confidence.",
            "Transcription accuracy requires separate evaluation.",
        ],
    }  # Construct the multilingual research dataset

    directory = (
        PROJECT_ROOT
        / "reports/generated/multilingual_speech"
        / experiment_id
    )  # Define the experiment output directory

    directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create a unique research directory

    output_path = directory / "experiment.json"  # Define the research dataset file

    output_path.write_text(
        json.dumps(
            output,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Save native-script multilingual results without encoding loss

    checksum = hashlib.sha256(
        output_path.read_bytes()
    ).hexdigest()  # Calculate the research dataset checksum

    (directory / "sha256.txt").write_text(
        checksum,
        encoding="ascii",
    )  # Save the integrity verification checksum

    print("\n===== MULTILINGUAL RESEARCH SUMMARY =====")

    print("Experiment ID:", experiment_id)

    print("Planned observations:", len(SAMPLES) * 2)

    print("Successful observations:", successful)

    print("Speech detected observations:", speech_detected)

    print("Dataset:", output_path)

    print("SHA256:", checksum)

    if successful != len(SAMPLES) * 2 or speech_detected != successful:

        raise RuntimeError(
            "Some multilingual observations failed."
        )  # Identify incomplete research execution

    print("[PASS] Multilingual speech research pilot completed.")


if __name__ == "__main__":

    main()  # Execute the multilingual research pilot
