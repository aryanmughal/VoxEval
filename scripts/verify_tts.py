
import wave  # Import WAV audio file processing
import json  # Import structured research result storage
import hashlib  # Import research artifact checksum generation

from pathlib import Path  # Import filesystem path management
from time import perf_counter  # Import high-resolution performance timing
from datetime import datetime, timezone  # Import UTC timestamps
from uuid import uuid4  # Import unique experiment identifiers
from importlib.metadata import version  # Import installed package version inspection

import numpy as np  # Import numerical audio analysis

from piper_tts import PiperVoice  # Import the Piper speech synthesis engine


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # Locate the project root

MODEL_NAME = "en_US-lessac-medium"  # Select the initial English voice

MODEL_PATH = (
    PROJECT_ROOT / "models/piper" / f"{MODEL_NAME}.onnx"
)  # Locate the trained neural voice model

CONFIG_PATH = Path(
    str(MODEL_PATH) + ".json"
)  # Locate the matching voice configuration

TEXT = (
    "Welcome to VoxEval AI. "
    "Machine learning enables computers to learn patterns from data. "
    "This speech was generated locally using the Piper text to speech engine."
)  # Define the controlled speech synthesis text


def calculate_sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()  # Calculate the file integrity checksum


def inspect_audio(path):

    with wave.open(str(path), "rb") as audio:

        channels = audio.getnchannels()  # Retrieve the audio channel count

        sample_rate = audio.getframerate()  # Retrieve the audio sampling rate

        sample_width = audio.getsampwidth()  # Retrieve the sample width

        frame_count = audio.getnframes()  # Retrieve the total audio frame count

        raw_audio = audio.readframes(
            frame_count
        )  # Read the generated PCM audio samples

    if frame_count <= 0 or sample_rate <= 0:

        raise RuntimeError(
            "Generated audio is empty or invalid."
        )  # Reject invalid generated audio

    if sample_width != 2:

        raise RuntimeError(
            "Expected 16-bit PCM audio."
        )  # Validate the generated PCM format

    samples = np.frombuffer(
        raw_audio,
        dtype="<i2",
    ).astype(np.float64) / 32768.0  # Normalize PCM samples

    duration = frame_count / sample_rate  # Calculate audio duration

    peak_amplitude = float(
        np.max(np.abs(samples))
    )  # Calculate the maximum normalized audio amplitude

    rms_amplitude = float(
        np.sqrt(np.mean(samples ** 2))
    )  # Calculate root mean square audio amplitude

    if rms_amplitude <= 0:

        raise RuntimeError(
            "Generated audio contains only silence."
        )  # Reject completely silent audio

    return {
        "channels": channels,
        "sample_rate": sample_rate,
        "sample_width_bytes": sample_width,
        "frame_count": frame_count,
        "duration_seconds": duration,
        "file_size_bytes": path.stat().st_size,
        "peak_amplitude": peak_amplitude,
        "rms_amplitude": rms_amplitude,
    }  # Return generated audio properties


def main():

    if not MODEL_PATH.is_file():

        raise FileNotFoundError(
            MODEL_PATH
        )  # Verify the trained voice model exists

    if not CONFIG_PATH.is_file():

        raise FileNotFoundError(
            CONFIG_PATH
        )  # Verify the voice configuration exists

    experiment_id = str(
        uuid4()
    )  # Generate a unique synthesis experiment identifier

    output_directory = (
        PROJECT_ROOT
        / "reports/generated/tts"
        / experiment_id
    )  # Define the experiment output directory

    output_directory.mkdir(
        parents=True,
        exist_ok=False,
    )  # Create the unique experiment directory

    audio_path = (
        output_directory / "speech_sample.wav"
    )  # Define the generated speech output file

    print("\n===== PIPER MODEL INITIALIZATION =====")

    load_start = perf_counter()  # Record model initialization start time

    voice = PiperVoice.load(
        str(MODEL_PATH),
        use_cuda=False,
    )  # Initialize the Piper model using CPU inference

    load_seconds = (
        perf_counter() - load_start
    )  # Calculate voice model initialization latency

    print("[PASS] Piper voice model initialized.")

    print("\n===== SPEECH SYNTHESIS =====")

    synthesis_start = perf_counter()  # Record speech synthesis start time

    with wave.open(
        str(audio_path),
        "wb",
    ) as wav_file:

        voice.synthesize_wav(
            TEXT,
            wav_file,
        )  # Generate speech and write the WAV audio file

    synthesis_seconds = max(
        perf_counter() - synthesis_start,
        1e-9,
    )  # Calculate synthesis and WAV writing duration

    audio = inspect_audio(
        audio_path
    )  # Validate and inspect the generated audio

    duration = audio[
        "duration_seconds"
    ]  # Retrieve generated speech duration

    real_time_factor = (
        synthesis_seconds / duration
    )  # Calculate speech synthesis real-time factor

    processing_speed = (
        duration / synthesis_seconds
    )  # Calculate speech generation speed

    metrics = {
        "model_load_seconds": load_seconds,
        "synthesis_seconds": synthesis_seconds,
        "total_processing_seconds": (
            load_seconds + synthesis_seconds
        ),
        "real_time_factor": real_time_factor,
        "processing_speed": processing_speed,
        "input_characters": len(TEXT),
        "input_words": len(TEXT.split()),
    }  # Construct speech synthesis performance measurements

    result = {
        "schema_version": "1.0",
        "experiment_id": experiment_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "engine": "piper",
        "engine_version": version("piper-tts"),
        "onnxruntime_version": version("onnxruntime"),
        "model": MODEL_NAME,
        "device": "cpu",
        "input_text": TEXT,
        "model_sha256": calculate_sha256(MODEL_PATH),
        "config_sha256": calculate_sha256(CONFIG_PATH),
        "audio_sha256": calculate_sha256(audio_path),
        "audio": audio,
        "metrics": metrics,
        "success": True,
    }  # Preserve the complete speech synthesis experiment

    result_path = (
        output_directory / "experiment.json"
    )  # Define the research result file

    result_path.write_text(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )  # Save the structured speech synthesis results

    checksum = calculate_sha256(
        result_path
    )  # Calculate the experiment dataset checksum

    (output_directory / "sha256.txt").write_text(
        checksum,
        encoding="ascii",
    )  # Preserve the research integrity checksum

    print("\n===== SPEECH SYNTHESIS RESULTS =====")

    print("Experiment ID:", experiment_id)

    print("Engine: Piper")

    print("Engine version:", result["engine_version"])

    print("Voice model:", MODEL_NAME)

    print("Device: CPU")

    print("Input text:", TEXT)

    print("\n===== AUDIO PROPERTIES =====")

    print(json.dumps(audio, indent=4))

    print("\n===== PERFORMANCE METRICS =====")

    print(json.dumps(metrics, indent=4))

    print("\nAudio file:", audio_path)

    print("Research dataset:", result_path)

    print("Dataset SHA256:", checksum)

    print("\n[PASS] Piper speech synthesis completed.")


if __name__ == "__main__":

    main()  # Execute the first Piper synthesis experiment
