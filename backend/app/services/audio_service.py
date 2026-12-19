
import json  # Import FFprobe JSON processing
import math  # Import numerical validation
import subprocess  # Import FFmpeg process execution

from pathlib import Path  # Import filesystem path handling

from backend.app.core.config import settings  # Import application configuration
from backend.app.schemas.speech import AudioMetadata  # Import audio metadata schema


class AudioValidationError(ValueError):
    pass  # Define invalid audio input errors


class AudioProcessingError(RuntimeError):
    pass  # Define audio processing infrastructure errors


class AudioService:

    ALLOWED_EXTENSIONS = {
        ".wav",
        ".mp3",
        ".m4a",
        ".ogg",
        ".webm",
        ".flac",
        ".aac",
        ".mp4",
    }  # Define supported audio containers

    def validate_upload(self, filename, size_bytes):

        extension = Path(filename).suffix.lower()  # Retrieve the uploaded file extension

        if extension not in self.ALLOWED_EXTENSIONS:

            raise AudioValidationError(
                "Unsupported audio file format."
            )  # Reject unsupported audio formats

        if size_bytes <= 0:

            raise AudioValidationError(
                "Uploaded audio file is empty."
            )  # Reject empty audio files

        maximum_bytes = (
            settings.audio_max_upload_mb * 1024 * 1024
        )  # Convert the upload limit into bytes

        if size_bytes > maximum_bytes:

            raise AudioValidationError(
                "Uploaded audio exceeds the configured size limit."
            )  # Reject oversized audio files

    def execute_command(self, command):

        try:

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=settings.audio_processing_timeout,
                check=False,
            )  # Execute the audio processing command

        except FileNotFoundError as exc:

            raise AudioProcessingError(
                "FFmpeg or FFprobe is not available."
            ) from exc  # Handle missing audio processing tools

        except subprocess.TimeoutExpired as exc:

            raise AudioProcessingError(
                "Audio processing timed out."
            ) from exc  # Handle audio processing timeouts

        if result.returncode != 0:

            raise AudioValidationError(
                "Audio could not be decoded or processed."
            )  # Reject malformed or unsupported audio content

        return result.stdout  # Return the command output

    def probe_audio(self, path):

        output = self.execute_command([
            "ffprobe",
            "-v", "error",
            "-select_streams", "a:0",
            "-show_entries",
            "format=duration:stream=sample_rate,channels",
            "-of", "json",
            str(path),
        ])  # Inspect the first audio stream

        try:

            data = json.loads(output)  # Decode audio metadata

            stream = data["streams"][0]  # Retrieve the first audio stream

            duration = float(
                data["format"]["duration"]
            )  # Retrieve the audio duration

            sample_rate = int(
                stream["sample_rate"]
            )  # Retrieve the audio sampling rate

            channels = int(
                stream["channels"]
            )  # Retrieve the number of audio channels

        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
        ) as exc:

            raise AudioValidationError(
                "Invalid or incomplete audio metadata."
            ) from exc  # Reject malformed audio metadata

        if (
            not math.isfinite(duration)
            or duration <= 0
            or sample_rate <= 0
            or channels <= 0
        ):

            raise AudioValidationError(
                "Invalid audio properties."
            )  # Reject invalid audio properties

        return {
            "duration": duration,
            "sample_rate": sample_rate,
            "channels": channels,
        }  # Return validated audio properties

    def preprocess(
        self,
        input_path,
        output_path,
        original_filename,
    ):

        input_path = Path(input_path)  # Normalize the input path
        output_path = Path(output_path)  # Normalize the output path

        if input_path.resolve() == output_path.resolve():

            raise AudioValidationError(
                "Input and output paths must differ."
            )  # Protect the original audio file

        size_bytes = input_path.stat().st_size  # Measure the original audio size

        self.validate_upload(
            original_filename,
            size_bytes,
        )  # Validate the uploaded audio

        original = self.probe_audio(
            input_path
        )  # Inspect the original audio

        if (
            original["duration"]
            > settings.audio_max_duration_seconds
        ):

            raise AudioValidationError(
                "Audio exceeds the configured duration limit."
            )  # Reject excessively long audio

        self.execute_command([
            "ffmpeg",
            "-nostdin",
            "-v", "error",
            "-y",
            "-i", str(input_path),
            "-map", "0:a:0",
            "-vn",
            "-sn",
            "-dn",
            "-ac", "1",
            "-ar", str(settings.audio_sample_rate),
            "-c:a", "pcm_s16le",
            "-t", str(settings.audio_max_duration_seconds + 1),
            str(output_path),
        ])  # Convert audio into standardized mono PCM WAV

        processed = self.probe_audio(
            output_path
        )  # Verify the processed audio

        if (
            processed["sample_rate"] != settings.audio_sample_rate
            or processed["channels"] != 1
        ):

            raise AudioProcessingError(
                "Audio normalization failed."
            )  # Reject incorrect normalized audio properties

        if (
            processed["duration"]
            > settings.audio_max_duration_seconds
        ):

            raise AudioValidationError(
                "Decoded audio exceeds the duration limit."
            )  # Validate actual decoded audio duration

        return AudioMetadata(
            filename=original_filename,
            original_size_bytes=size_bytes,
            original_duration_seconds=original["duration"],
            sample_rate=processed["sample_rate"],
            channels=processed["channels"],
            processed_duration_seconds=processed["duration"],
        )  # Return standardized audio metadata


audio_service = AudioService()  # Initialize the reusable audio service
