
from time import perf_counter  # Import high-resolution performance timing

from pydantic import ValidationError  # Import request validation errors

from starlette.concurrency import run_in_threadpool  # Execute blocking synthesis outside the event loop

from backend.app.schemas.speech import SpeechResponse  # Import recognized speech information

from backend.app.schemas.tts import TTSRequest  # Import speech synthesis request validation

from backend.app.schemas.spoken_voice import (
    SpokenVoiceMetrics,
    SpokenVoiceResponse,
)  # Import unified spoken conversation schemas

from backend.app.services.voice_service import voice_service  # Reuse the existing ASR–LLM service

from backend.app.services.piper_service import (
    piper_service,
    PiperServiceError,
    TTSValidationError,
)  # Reuse the existing Piper synthesis service


class SpokenVoiceService:

    def __init__(
        self,
        conversation_voice_service=None,
        synthesis_service=None,
    ):

        self.voice_service = (
            conversation_voice_service
            if conversation_voice_service is not None
            else voice_service
        )  # Reuse or inject the ASR–LLM service

        self.tts_service = (
            synthesis_service
            if synthesis_service is not None
            else piper_service
        )  # Reuse or inject the Piper service


    async def respond(
        self,
        conversation_id: str,
        speech: SpeechResponse,
        temperature: float = 0.3,
        max_tokens: int = 128,
        speed: float = 1.0,
        volume: float = 1.0,
    ):

        started = perf_counter()  # Start timing the post-ASR pipeline

        voice_result = await self.voice_service.respond(
            conversation_id=conversation_id,
            speech=speech,
            temperature=temperature,
            max_tokens=max_tokens,
        )  # Generate and persist the conversational response

        response_text = (
            voice_result.conversation.response
        )  # Retrieve the generated LLM response

        tts_result = None  # Initialize optional synthesized speech

        tts_error = None  # Initialize optional synthesis error information

        tts_started = perf_counter()  # Start timing the synthesis stage

        try:

            tts_request = TTSRequest(
                text=response_text,
                speed=speed,
                volume=volume,
            )  # Validate the generated text and synthesis parameters

            tts_result = await run_in_threadpool(
                self.tts_service.synthesize,
                tts_request,
            )  # Generate speech without blocking the asynchronous event loop

        except (
            PiperServiceError,
            TTSValidationError,
            ValidationError,
        ):

            tts_error = (
                "Speech synthesis unavailable. "
                "The text response has been preserved."
            )  # Preserve successful conversational processing

        tts_seconds = (
            perf_counter() - tts_started
        )  # Measure the attempted synthesis stage

        asr_seconds = (
            speech.metrics.total_processing_seconds
        )  # Retrieve measured speech recognition processing time

        end_to_end_seconds = (
            asr_seconds + perf_counter() - started
        )  # Combine ASR and post-ASR processing times

        metrics = SpokenVoiceMetrics(
            asr_seconds=asr_seconds,
            llm_seconds=voice_result.metrics.llm_processing_seconds,
            tts_seconds=tts_seconds,
            end_to_end_seconds=end_to_end_seconds,
            asr_real_time_factor=speech.metrics.real_time_factor,
            tts_real_time_factor=(
                tts_result.metrics.real_time_factor
                if tts_result is not None
                else None
            ),
            response_audio_duration_seconds=(
                tts_result.audio.duration_seconds
                if tts_result is not None
                else None
            ),
            llm_tokens_per_second=(
                voice_result.conversation.metrics.tokens_per_second
            ),
        )  # Construct unified voice pipeline measurements

        return SpokenVoiceResponse(
            conversation_id=conversation_id,
            voice=voice_result,
            tts=tts_result,
            audio_available=tts_result is not None,
            tts_error=tts_error,
            metrics=metrics,
        )  # Return the complete spoken conversation result


spoken_voice_service = SpokenVoiceService()  # Create the reusable spoken conversation service
