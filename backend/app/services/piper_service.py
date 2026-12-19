
import hashlib  # Import audio integrity checksum generation
import wave  # Import WAV audio processing

from pathlib import Path  # Import filesystem path management
from threading import Lock  # Import thread synchronization
from time import perf_counter  # Import performance timing
from uuid import UUID, uuid4  # Import unique audio identifiers

import numpy as np  # Import numerical audio analysis

from piper_tts import PiperVoice, SynthesisConfig  # Import Piper synthesis components

from backend.app.core.config import settings  # Import application configuration

from backend.app.schemas.tts import (
    TTSRequest,
    TTSResponse,
    TTSAudioMetadata,
    TTSMetrics,
)  # Import TTS request and response schemas


PROJECT_ROOT = Path(__file__).resolve().parents[3]  # Locate the project root


class TTSValidationError(ValueError):

    pass  # Represent invalid synthesis requests


class PiperServiceError(RuntimeError):

    pass  # Represent model initialization or synthesis failures


class PiperService:

    def __init__(
        self,
        model_directory=None,
        output_directory=None,
    ):

        self.model_name = settings.tts_model  # Select the configured voice

        self.model_directory = Path(
            model_directory
            if model_directory is not None
            else PROJECT_ROOT / settings.tts_model_directory
        ).resolve()  # Locate the model storage directory

        self.output_directory = Path(
            output_directory
            if output_directory is not None
            else PROJECT_ROOT / settings.tts_output_directory
        ).resolve()  # Locate the generated audio directory

        self.model_path = (
            self.model_directory / f"{self.model_name}.onnx"
        )  # Locate the trained voice model

        self.config_path = Path(
            str(self.model_path) + ".json"
        )  # Locate the matching model configuration

        self._voice = None  # Defer model initialization until needed

        self._lock = Lock()  # Serialize access to the shared synthesis model


    def get_status(self):

        return {
            "engine": "piper",
            "voice": self.model_name,
            "device": "cpu",
            "loaded": self._voice is not None,
            "model_exists": self.model_path.is_file(),
            "config_exists": self.config_path.is_file(),
        }  # Return the current model availability and loading status


    def _load_model(self):

        if self._voice is not None:

            return 0.0, False  # Reuse the previously initialized voice

        if not self.model_path.is_file():

            raise PiperServiceError(
                "Piper voice model was not found."
            )  # Reject missing model files

        if not self.config_path.is_file():

            raise PiperServiceError(
                "Piper voice configuration was not found."
            )  # Reject missing configuration files

        started = perf_counter()  # Record initialization start time

        try:

            self._voice = PiperVoice.load(
                str(self.model_path),
                use_cuda=False,
            )  # Initialize the configured CPU voice model

        except Exception as exc:

            raise PiperServiceError(
                "Piper voice initialization failed."
            ) from exc  # Convert initialization errors into service errors

        return perf_counter() - started, True  # Return model initialization metrics


    @staticmethod
    def inspect_audio(path):

        with wave.open(str(path), "rb") as audio:

            channels = audio.getnchannels()  # Retrieve audio channel count

            sample_rate = audio.getframerate()  # Retrieve sampling frequency

            sample_width = audio.getsampwidth()  # Retrieve PCM sample width

            frame_count = audio.getnframes()  # Retrieve generated frame count

            compression = audio.getcomptype()  # Retrieve WAV compression format

            raw_audio = audio.readframes(
                frame_count
            )  # Read generated PCM samples

        if (
            frame_count <= 0
            or sample_rate <= 0
            or channels != 1
            or sample_width != 2
            or compression != "NONE"
        ):

            raise PiperServiceError(
                "Generated WAV audio is invalid."
            )  # Validate the expected mono PCM16 audio format

        if len(raw_audio) != frame_count * channels * sample_width:

            raise PiperServiceError(
                "Generated audio is incomplete."
            )  # Reject truncated PCM data

        samples = np.frombuffer(
            raw_audio,
            dtype="<i2",
        ).astype(np.float64) / 32768.0  # Normalize PCM16 audio samples

        peak = float(
            np.max(np.abs(samples))
        )  # Calculate normalized peak amplitude

        rms = float(
            np.sqrt(np.mean(samples ** 2))
        )  # Calculate normalized RMS amplitude

        if rms <= 0:

            raise PiperServiceError(
                "Generated audio contains only silence."
            )  # Reject silent audio output

        checksum = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()  # Calculate the generated audio checksum

        return TTSAudioMetadata(
            filename=path.name,
            sample_rate=sample_rate,
            channels=channels,
            sample_width_bytes=sample_width,
            frame_count=frame_count,
            duration_seconds=frame_count / sample_rate,
            file_size_bytes=path.stat().st_size,
            peak_amplitude=peak,
            rms_amplitude=rms,
            sha256=checksum,
        )  # Return validated audio properties


    def get_audio_path(self, audio_id: UUID):

        safe_id = UUID(str(audio_id))  # Validate and normalize the audio identifier

        path = (
            self.output_directory / f"{safe_id}.wav"
        )  # Construct the corresponding audio filename

        if not path.is_file():

            raise FileNotFoundError(
                "Generated audio was not found."
            )  # Reject missing audio files

        return path  # Return the validated audio path


    def synthesize(self, request: TTSRequest):

        total_started = perf_counter()  # Measure complete service processing time

        text = request.text.strip()  # Normalize the synthesis text

        voice_name = (
            request.voice or self.model_name
        )  # Select the requested or default voice

        if not text:

            raise TTSValidationError(
                "Synthesis text cannot be empty."
            )  # Reject blank text

        if len(text) > settings.tts_max_text_length:

            raise TTSValidationError(
                "Synthesis text exceeds the configured limit."
            )  # Enforce the configured text limit

        if voice_name != self.model_name:

            raise TTSValidationError(
                "Requested voice is not configured."
            )  # Reject unsupported voice models

        audio_id = uuid4()  # Generate a unique audio identifier

        output_path = (
            self.output_directory / f"{audio_id}.wav"
        )  # Define the final audio filename

        temporary_path = (
            self.output_directory / f"{audio_id}.tmp"
        )  # Define the temporary synthesis filename

        try:

            self.output_directory.mkdir(
                parents=True,
                exist_ok=True,
            )  # Create the local audio storage directory

            with self._lock:

                load_seconds, loaded_for_request = (
                    self._load_model()
                )  # Initialize or reuse the shared Piper voice

                synthesis_config = SynthesisConfig(
                    length_scale=1.0 / request.speed,
                    volume=request.volume,
                )  # Configure speaking speed and output volume

                synthesis_started = perf_counter()  # Record synthesis start time

                with wave.open(
                    str(temporary_path),
                    "wb",
                ) as wav_file:

                    self._voice.synthesize_wav(
                        text,
                        wav_file,
                        syn_config=synthesis_config,
                    )  # Generate speech using the configured voice

                synthesis_seconds = max(
                    perf_counter() - synthesis_started,
                    1e-9,
                )  # Calculate synthesis and WAV writing latency

            audio = self.inspect_audio(
                temporary_path
            )  # Validate the generated audio before publication

            temporary_path.replace(
                output_path
            )  # Publish the completed audio file atomically

            audio = audio.model_copy(
                update={"filename": output_path.name}
            )  # Update metadata with the final audio filename

            duration = audio.duration_seconds  # Retrieve generated audio duration

            metrics = TTSMetrics(
                model_load_seconds=load_seconds,
                synthesis_seconds=synthesis_seconds,
                total_processing_seconds=max(
                    perf_counter() - total_started,
                    1e-9,
                ),
                real_time_factor=synthesis_seconds / duration,
                processing_speed=duration / synthesis_seconds,
                input_characters=len(text),
                input_words=len(text.split()),
                model_loaded_for_request=loaded_for_request,
            )  # Construct synthesis performance measurements

            return TTSResponse(
                audio_id=audio_id,
                voice=voice_name,
                text=text,
                speed=request.speed,
                volume=request.volume,
                audio_url=f"/api/v1/tts/audio/{audio_id}",
                audio=audio,
                metrics=metrics,
            )  # Return the generated speech and research metrics

        except Exception as exc:

            temporary_path.unlink(
                missing_ok=True
            )  # Remove incomplete temporary audio

            output_path.unlink(
                missing_ok=True
            )  # Remove unpublished or failed audio output

            if isinstance(exc, PiperServiceError):

                raise  # Preserve existing service error information

            raise PiperServiceError(
                "Speech synthesis failed."
            ) from exc  # Convert unexpected synthesis failures


piper_service = PiperService()  # Create the reusable application TTS service
