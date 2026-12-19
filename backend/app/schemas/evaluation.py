from pydantic import BaseModel, ConfigDict, Field, model_validator  # Validate research inputs

class EvaluationRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True, allow_inf_nan=False)  # Reject unknown and nonfinite inputs
    question: str = Field(min_length=1, max_length=4000)  # Question under evaluation
    answer: str = Field(min_length=1, max_length=6000)  # Candidate response
    reference: str | None = Field(default=None, min_length=1, max_length=6000)  # Optional trusted evidence
    reference_transcript: str | None = Field(default=None, min_length=1, max_length=4000)  # Human transcription
    transcript: str | None = Field(default=None, max_length=4000)  # ASR hypothesis, including empty output
    judge: bool = True  # Allow objective-only runs
    judge_model: str | None = Field(default=None, min_length=1, max_length=100)  # Local Ollama model
    latency_seconds: float | None = Field(default=None, ge=0)  # User-supplied telemetry
    generated_tokens: int | None = Field(default=None, ge=0)  # User-supplied token count
    generation_seconds: float | None = Field(default=None, gt=0)  # Generation duration, not total latency

    @model_validator(mode='after')
    def paired_transcripts(self):
        if (self.reference_transcript is None) != (self.transcript is None):  # Require both ASR inputs
            raise ValueError('Provide both reference transcript and hypothesis')
        return self
