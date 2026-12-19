from unittest.mock import patch  # Import dependency mocking

import pytest  # Import test utilities
from pydantic import ValidationError  # Import validation errors
from backend.app.core.streaming_policy import StreamingTimeoutPolicy, streaming_timeout_policy  # Import production defaults
from benchmarks.benchmark_config import BenchmarkConfig  # Import research configuration
from benchmarks.llm_benchmark import LLMBenchmark  # Import benchmark engine


def test_research_defaults():  # Verify research deadlines
    policy = BenchmarkConfig().streaming_policy  # Read research defaults
    assert (policy.first_text_timeout_seconds, policy.idle_timeout_seconds, policy.total_timeout_seconds) == (120, 60, 300)  # Check all deadlines


def test_production_unchanged():  # Verify production isolation
    assert (streaming_timeout_policy.first_text_timeout_seconds, streaming_timeout_policy.idle_timeout_seconds, streaming_timeout_policy.total_timeout_seconds) == (30, 15, 300)  # Check interactive defaults


def test_independent_configs():  # Verify independent configuration objects
    first, second = BenchmarkConfig(), BenchmarkConfig()  # Create independent configurations
    assert first.streaming_policy is not second.streaming_policy  # Reject shared mutable policy


def test_invalid_policy():  # Verify deadline validation
    with pytest.raises(ValidationError):  # Expect inconsistent deadline rejection
        StreamingTimeoutPolicy(first_text_timeout_seconds=120, total_timeout_seconds=60)  # Submit invalid deadlines


def test_service_receives_policy():  # Verify the actual service constructor receives research settings
    config = BenchmarkConfig()  # Create research settings
    with patch("benchmarks.llm_benchmark.OllamaStreamService") as factory:  # Avoid live inference
        benchmark = LLMBenchmark(config)  # Construct the benchmark
        factory.assert_called_once_with(deadline_policy=benchmark.config.streaming_policy)  # Verify policy wiring
        assert benchmark.stream_service is factory.return_value  # Verify instance isolation


def test_serialized_policy():  # Verify reproducibility metadata serialization
    data = BenchmarkConfig().model_dump(mode="json")  # Serialize benchmark settings
    assert data["streaming_policy"]["first_text_timeout_seconds"] == 120  # Verify recorded deadline
