
from pydantic import BaseModel, Field, model_validator  # Import configuration validation utilities


class StreamingTimeoutPolicy(BaseModel):  # Define configurable streaming deadlines

    first_text_timeout_seconds: float = Field(default=30.0, gt=0, le=600)  # Maximum wait for the first text fragment

    idle_timeout_seconds: float = Field(default=15.0, gt=0, le=600)  # Maximum wait between text fragments

    total_timeout_seconds: float = Field(default=300.0, gt=0, le=3600)  # Maximum total inference duration

    @model_validator(mode="after")  # Validate relationships between timeout settings
    def validate_timeout_relationships(self):

        if self.first_text_timeout_seconds > self.total_timeout_seconds:  # Check the first-text deadline
            raise ValueError("First-text timeout cannot exceed total timeout.")  # Reject inconsistent settings

        if self.idle_timeout_seconds > self.total_timeout_seconds:  # Check the idle deadline
            raise ValueError("Idle timeout cannot exceed total timeout.")  # Reject inconsistent settings

        return self  # Return the validated timeout policy


streaming_timeout_policy = StreamingTimeoutPolicy()  # Create the default streaming timeout configuration
