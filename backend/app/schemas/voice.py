
from pydantic import BaseModel, Field  # Import response validation

from backend.app.schemas.speech import SpeechResponse  # Import speech recognition results

from backend.app.schemas.conversation import (
    ConversationTurnResponse,
)  # Import existing conversational LLM response


class VoiceMetrics(BaseModel):

    speech_processing_seconds: float = Field(ge=0)  # Speech recognition pipeline duration

    llm_processing_seconds: float = Field(ge=0)  # Conversational LLM service duration

    total_processing_seconds: float = Field(ge=0)  # Combined voice pipeline duration


class VoiceResponse(BaseModel):

    success: bool = True  # Indicate successful voice conversation

    conversation_id: str  # Identify the persistent conversation

    speech: SpeechResponse  # Preserve original speech recognition evidence

    conversation: ConversationTurnResponse  # Preserve LLM response and conversation metrics

    metrics: VoiceMetrics  # Preserve combined performance measurements
