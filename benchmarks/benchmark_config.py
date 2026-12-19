from pydantic import BaseModel, Field  # Import configuration validation


from backend.app.core.streaming_policy import StreamingTimeoutPolicy  # Reuse validated deadline settings


class BenchmarkPrompt(BaseModel):  # Define a standardized research prompt

    prompt_id: str  # Store the unique prompt identifier

    category: str  # Store the research category

    text: str = Field(min_length=1)  # Store the benchmark prompt


class BenchmarkConfig(BaseModel):  # Define controlled experiment parameters

    experiment_name: str = "VoxEval AI Initial LLM Benchmark"  # Define the research experiment name

    model: str = "qwen2.5:3b"  # Select the installed local language model

    temperature: float = Field(default=0.1, ge=0, le=2)  # Control generation randomness

    max_tokens: int = Field(default=128, ge=1, le=2048)  # Limit generated output tokens

    repetitions: int = Field(default=5, ge=1, le=100)  # Define repeated measurements per prompt

    warmup_runs: int = Field(default=1, ge=0, le=10)  # Define unrecorded warm-up requests

    cooldown_seconds: float = Field(default=1.0, ge=0, le=60)  # Define the interval between requests

    streaming_policy: StreamingTimeoutPolicy = Field(default_factory=lambda: StreamingTimeoutPolicy(first_text_timeout_seconds=120.0, idle_timeout_seconds=60.0, total_timeout_seconds=300.0))  # Configure independent research deadlines

    system_prompt: str = "You are a concise and accurate AI assistant."  # Standardize model instructions       


BENCHMARK_PROMPTS = [  # Define the initial standardized benchmark dataset

    BenchmarkPrompt(
        prompt_id="P001",
        category="factual",
        text="Explain artificial intelligence in two short sentences.",
    ),  # Evaluate factual explanation

    BenchmarkPrompt(
        prompt_id="P002",
        category="reasoning",
        text="If a train travels 120 kilometres in two hours, calculate its average speed and explain your answer.",
    ),  # Evaluate basic mathematical reasoning

    BenchmarkPrompt(
        prompt_id="P003",
        category="conversational",
        text="I am nervous about my first technical interview. Give me three concise and practical suggestions.",
    ),  # Evaluate conversational response generation

]


benchmark_config = BenchmarkConfig()  # Create the default validated research configuration

