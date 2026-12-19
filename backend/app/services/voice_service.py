
from time import perf_counter  # Import high-resolution performance timing

from backend.app.schemas.speech import SpeechResponse  # Import speech recognition results

from backend.app.schemas.conversation import (
    ConversationMessageRequest,
)  # Import the existing conversation request schema

from backend.app.schemas.voice import (
    VoiceMetrics,
    VoiceResponse,
)  # Import voice conversation response schemas

from backend.app.services.conversation_service import (
    conversation_service,
)  # Import the existing persistent conversation service


class NoSpeechDetectedError(ValueError):

    pass  # Define empty speech recognition errors


class VoiceService:

    def __init__(self, llm_service=None):

        self.llm_service = (
            llm_service if llm_service is not None
            else conversation_service
        )  # Reuse the existing conversational LLM service

    async def respond(
        self,
        conversation_id: str,
        speech: SpeechResponse,
        temperature: float = 0.3,
        max_tokens: int = 128,
    ):

        transcript = speech.transcript.strip()  # Retrieve the recognized speech

        if not speech.speech_detected or not transcript:

            raise NoSpeechDetectedError(
                "No recognizable speech was detected."
            )  # Prevent empty speech from reaching the LLM

        request = ConversationMessageRequest(
            prompt=transcript,
            temperature=temperature,
            max_tokens=max_tokens,
        )  # Convert recognized speech into a conversation request

        started = perf_counter()  # Record LLM processing start time

        turn = await self.llm_service.send_message(
            conversation_id,
            request,
        )  # Generate and persist the conversational response

        llm_seconds = perf_counter() - started  # Calculate LLM service duration

        speech_seconds = (
            speech.metrics.total_processing_seconds
        )  # Retrieve speech recognition processing duration

        metrics = VoiceMetrics(
            speech_processing_seconds=speech_seconds,
            llm_processing_seconds=llm_seconds,
            total_processing_seconds=speech_seconds + llm_seconds,
        )  # Construct combined pipeline performance metrics

        return VoiceResponse(
            conversation_id=conversation_id,
            speech=speech,
            conversation=turn,
            metrics=metrics,
        )  # Return the complete voice conversation result


voice_service = VoiceService()  # Initialize the reusable voice conversation service
