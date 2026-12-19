
from pydantic import BaseModel, Field  # Import data validation and field configuration tools


class ChatRequest(BaseModel):  # Define the structure of an incoming chat request

    prompt: str = Field(  # Define the user's input prompt
        ... ,  # Make the prompt a required field
        min_length=1,  # Prevent completely empty prompts
        max_length=10000,  # Limit the maximum input length
        description="User message sent to the conversational AI model",
    )

    model: str | None = Field(  # Allow an optional model selection
        default=None,  # Use the configured default model when omitted
        description="Optional Ollama model name",
    )

    temperature: float = Field(  # Define the model's sampling temperature
        default=0.7,  # Set a balanced default sampling value
        ge=0.0,  # Define the minimum permitted value
        le=2.0,  # Define the maximum permitted value
    )

    max_tokens: int = Field(  # Define the maximum number of generated tokens
        default=256,  # Limit the default response length
        ge=1,  # Require at least one generated token
        le=2048,  # Limit excessive resource consumption
    )


class PerformanceMetrics(BaseModel):  # Define measurable LLM performance statistics

    response_time_seconds: float  # Store the total client-side request duration

    generation_time_seconds: float  # Store the model's token generation duration

    generated_tokens: int  # Store the number of generated output tokens

    prompt_tokens: int  # Store the number of processed input tokens

    tokens_per_second: float  # Store the model's generation throughput

    model_load_time_seconds: float  # Store the reported model loading duration


class ChatResponse(BaseModel):  # Define the structure of a successful chat response

    model: str  # Store the language model used for inference

    prompt: str  # Store the original user prompt

    response: str  # Store the AI-generated answer

    metrics: PerformanceMetrics  # Include the measured performance statistics

    success: bool = True  # Indicate that the request completed successfully
