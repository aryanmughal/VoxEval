
from pathlib import Path  # Import filesystem path management
from time import perf_counter  # Import high-resolution timing

from faster_whisper import WhisperModel  # Import Faster-Whisper


PROJECT_ROOT = Path(__file__).resolve().parents[1]  # Locate the project root

AUDIO_PATH = (
    PROJECT_ROOT / "datasets/audio_samples/english_sample.wav"
)  # Locate the controlled speech sample

REFERENCE_TEXT = (
    "VoxEval AI is a research platform for evaluating "
    "speech conversational artificial intelligence systems."
)  # Preserve the original spoken sentence


def main():

    if not AUDIO_PATH.is_file():

        raise FileNotFoundError(
            f"Audio file not found: {AUDIO_PATH}"
        )  # Reject missing audio files

    print("\n===== WHISPER MODEL INITIALIZATION =====")

    load_start = perf_counter()  # Record model initialization start time

    model = WhisperModel(
        "base",  # Select the multilingual Whisper base model
        device="cpu",  # Execute inference using the CPU
        compute_type="int8",  # Enable optimized INT8 computation
        cpu_threads=2,  # Use two CPU threads
        num_workers=1,  # Use one inference worker
        local_files_only=True,  # Use the previously downloaded model
    )

    load_time = perf_counter() - load_start  # Calculate model loading duration

    print("[PASS] Whisper model initialized.")

    print("\n===== SPEECH TRANSCRIPTION =====")

    start = perf_counter()  # Record transcription start time

    segments, info = model.transcribe(
        str(AUDIO_PATH),  # Provide the input audio file
        beam_size=3,  # Configure beam search
        vad_filter=True,  # Enable voice activity detection
        word_timestamps=True,  # Enable individual word timestamps
    )

    segments = list(segments)  # Consume the generator to complete inference

    elapsed = perf_counter() - start  # Calculate actual transcription duration

    transcript = " ".join(
        segment.text.strip()
        for segment in segments
    )  # Combine recognized speech segments

    if info.duration <= 0:

        raise ValueError(
            "Invalid audio duration."
        )  # Prevent division by zero

    rtf = elapsed / info.duration  # Calculate the real-time factor

    print("\n===== SPEECH RECOGNITION RESULTS =====")

    print("Model: base")

    print("Device: CPU")

    print("Compute type: INT8")

    print("Language:", info.language)

    print(
        "Language probability:",
        round(info.language_probability, 4),
    )

    print(
        "Audio duration:",
        round(info.duration, 4),
        "seconds",
    )

    print(
        "Model load time:",
        round(load_time, 4),
        "seconds",
    )

    print(
        "Transcription time:",
        round(elapsed, 4),
        "seconds",
    )

    print(
        "Real-time factor:",
        round(rtf, 4),
    )

    print(
        "Processing speed:",
        round(info.duration / elapsed, 4),
        "x",
    )

    print("Total segments:", len(segments))

    print("\nReference:", REFERENCE_TEXT)

    print("\nTranscript:", transcript)

    print("\n===== SEGMENT TIMESTAMPS =====")

    for segment in segments:

        print(
            f"[{segment.start:.2f}s - "
            f"{segment.end:.2f}s] "
            f"{segment.text.strip()}"
        )  # Display timestamped speech segments

    print("\n===== WORD TIMESTAMPS =====")

    for segment in segments:

        for word in segment.words or []:

            print(
                f"[{word.start:.2f}s - "
                f"{word.end:.2f}s] "
                f"{word.word.strip()} | "
                f"Probability: {word.probability:.4f}"
            )  # Display word-level timing and model probability

    if not transcript.strip():

        raise RuntimeError(
            "No speech was recognized."
        )  # Reject empty transcription results

    print(
        "\n[PASS] Faster-Whisper speech recognition completed."
    )


if __name__ == "__main__":

    main()  # Execute the speech recognition verification
