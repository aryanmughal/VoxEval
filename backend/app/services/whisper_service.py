
from threading import Lock  # Import thread synchronization
from time import perf_counter  # Import high-resolution performance timing

from faster_whisper import WhisperModel  # Import the speech recognition engine

from backend.app.core.config import settings  # Import application configuration
from backend.app.schemas.speech import (
    SpeechMetrics,
    SpeechResponse,
    SpeechSegment,
    SpeechWord,
)  # Import structured speech recognition schemas


class WhisperServiceError(RuntimeError):
    pass  # Define speech recognition service errors


class WhisperService:

    def __init__(self):

        self._model = None  # Delay model initialization until the first request

        self._lock = Lock()  # Prevent simultaneous inference and duplicate model loading

    def get_status(self):

        return {
            "model": settings.whisper_model,
            "device": settings.whisper_device,
            "compute_type": settings.whisper_compute_type,
            "loaded": self._model is not None,
            "cpu_threads": settings.whisper_cpu_threads,
            "num_workers": settings.whisper_num_workers,
        }  # Return the current speech recognition configuration

    def _load_model(self):

        if self._model is not None:

            return 0.0, False  # Reuse the previously initialized model

        started = perf_counter()  # Record model initialization start time

        try:

            self._model = WhisperModel(
                settings.whisper_model,
                device=settings.whisper_device,
                compute_type=settings.whisper_compute_type,
                cpu_threads=settings.whisper_cpu_threads,
                num_workers=settings.whisper_num_workers,
                local_files_only=settings.whisper_local_files_only,
            )  # Initialize the configured speech recognition model

        except Exception as exc:

            raise WhisperServiceError(
                "Whisper model initialization failed."
            ) from exc  # Handle model initialization failures

        return (
            perf_counter() - started,
            True,
        )  # Return initialization timing and loading status

    def transcribe(
        self,
        audio_path,
        audio_metadata,
        preprocessing_seconds=0.0,
        language=None,
        word_timestamps=True,
        initial_prompt=None,
    ):

        total_start = perf_counter()  # Record service processing start time

        with self._lock:

            load_seconds, loaded_now = (
                self._load_model()
            )  # Initialize or reuse the model safely

            started = perf_counter()  # Record transcription start time

            try:

                raw_segments, info = self._model.transcribe(
                    str(audio_path),
                    language=language,
                    task="transcribe",
                    beam_size=settings.whisper_beam_size,
                    vad_filter=True,
                    word_timestamps=word_timestamps,
                    initial_prompt=initial_prompt,
                )  # Execute multilingual speech recognition

                raw_segments = list(
                    raw_segments
                )  # Consume the generator to finish inference

            except Exception as exc:

                raise WhisperServiceError(
                    "Speech transcription failed."
                ) from exc  # Handle speech recognition failures

            transcription_seconds = max(
                perf_counter() - started,
                1e-9,
            )  # Calculate the actual transcription duration

        segments = []  # Initialize structured speech segments

        for segment in raw_segments:

            words = [
                SpeechWord(
                    start=word.start,
                    end=word.end,
                    word=word.word.strip(),
                    probability=word.probability,
                )
                for word in (segment.words or [])
            ]  # Convert individual words into structured objects

            segments.append(
                SpeechSegment(
                    segment_id=segment.id,
                    start=segment.start,
                    end=segment.end,
                    text=segment.text.strip(),
                    average_log_probability=segment.avg_logprob,
                    no_speech_probability=segment.no_speech_prob,
                    words=words,
                )
            )  # Preserve timestamped transcription segments

        transcript = " ".join(
            segment.text
            for segment in segments
            if segment.text
        )  # Combine all recognized speech segments

        duration = (
            audio_metadata.processed_duration_seconds
        )  # Retrieve the standardized audio duration

        total_seconds = (
            preprocessing_seconds
            + perf_counter()
            - total_start
        )  # Calculate preprocessing and speech service duration

        metrics = SpeechMetrics(
            preprocessing_seconds=preprocessing_seconds,
            model_load_seconds=load_seconds,
            transcription_seconds=transcription_seconds,
            total_processing_seconds=total_seconds,
            real_time_factor=transcription_seconds / duration,
            processing_speed=duration / transcription_seconds,
            segment_count=len(segments),
            word_count=len(transcript.split()),
            model_loaded_for_request=loaded_now,
        )  # Construct speech recognition performance measurements

        return SpeechResponse(
            speech_detected=bool(transcript.strip()),
            model=settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
            language=info.language,
            language_probability=info.language_probability,
            language_probabilities=({code: round(float(p), 4) for code, p in info.all_language_probs[:10]} if getattr(info, 'all_language_probs', None) else None),
            language_detection_automatic=language is None,
            transcript=transcript,
            audio=audio_metadata,
            metrics=metrics,
            segments=segments,
        )  # Return the complete speech recognition response


whisper_service = WhisperService()  # Initialize the reusable speech recognition service
