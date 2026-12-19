
from pydantic import BaseModel, Field, model_validator  # Import validated configuration tools


class ContextBenchmarkConfig(BaseModel):  # Define the context research configuration

    experiment_name: str = "VoxEval AI Context Length Benchmark"  # Define the experiment name

    model: str = "qwen2.5:3b"  # Select the local language model

    context_window: int = Field(default=4096, ge=512, le=32768)  # Define the requested context capacity

    target_context_tokens: tuple[int, ...] = (128, 256, 512, 1024, 2048)  # Define planned context levels

    repetitions: int = Field(default=5, ge=1, le=100)  # Define repetitions per context level

    temperature: float = Field(default=0.1, ge=0, le=2)  # Control generation randomness

    max_tokens: int = Field(default=64, ge=1, le=512)  # Limit generated output tokens

    safety_margin_tokens: int = Field(default=128, ge=32)  # Reserve additional context capacity

    random_seed: int = Field(default=42, ge=0)  # Define reproducible randomization

    warmup_runs: int = Field(default=1, ge=0, le=10)  # Define excluded warm-up requests

    cooldown_seconds: float = Field(default=1.0, ge=0, le=60)  # Define the delay between requests

    token_tolerance: float = Field(default=0.10, gt=0, le=0.25)  # Allow ten percent calibration error

    system_prompt: str = "You are a concise and accurate AI assistant."  # Define fixed system instructions

    research_question: str = "What is the capital of France? Answer using only the city name."  # Define the fixed research task

    expected_answer: str = "Paris"  # Define the expected answer


    @model_validator(mode="after")
    def validate_context_configuration(self):

        targets = self.target_context_tokens  # Retrieve configured context levels

        if not targets:
            raise ValueError("At least one context level is required.")  # Reject empty experiments

        if any(target < 64 for target in targets):
            raise ValueError("Context targets must be at least 64 tokens.")  # Reject impractical context levels

        if tuple(sorted(set(targets))) != targets:
            raise ValueError("Context targets must be unique and ascending.")  # Reject duplicate or unordered levels

        largest_target = max(targets)  # Identify the largest requested context

        upper_target = largest_target * (1 + self.token_tolerance)  # Include calibration tolerance

        required_capacity = (
            upper_target
            + self.max_tokens
            + self.safety_margin_tokens
        )  # Calculate the planned context budget

        if required_capacity > self.context_window:
            raise ValueError("Context targets exceed the available context budget.")  # Prevent unsafe configurations

        return self  # Return the validated configuration


context_config = ContextBenchmarkConfig()  # Create the default research configuration
