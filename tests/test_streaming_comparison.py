
import asyncio  # Import asynchronous test execution
from unittest.mock import AsyncMock  # Import controlled asynchronous mocking

import pytest  # Import the automated testing framework

from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import research configuration
from benchmarks.streaming_comparison import StreamingComparison  # Import the comparison engine
from scripts.run_streaming_comparison import matched_pairs, compare_metric  # Import comparison helpers

@pytest.fixture
def benchmark():

    config = BenchmarkConfig(
        repetitions=2,
        warmup_runs=0,
        cooldown_seconds=0,
    )  # Configure a lightweight mocked experiment

    engine = StreamingComparison(config)  # Initialize the comparison engine

    engine.residency = AsyncMock()  # Replace real model residency requests

    engine.residency.is_loaded.return_value = True  # Simulate a resident language model

    engine.streaming.warmup = AsyncMock()  # Disable actual model initialization

    engine.streaming.run_single = AsyncMock(
        return_value={
            "success": True,
            "response": "Streaming response",
            "metrics": {
                "ttft_approximation_seconds": 0.5,
                "total_latency_seconds": 5.0,
                "tokens_per_second": 8.0,
                "generated_tokens": 40,
            },
        }
    )  # Simulate successful streaming inference

    engine.non_streaming.run_single = AsyncMock(
        return_value={
            "success": True,
            "response": "Non-streaming response",
            "metrics": {
                "ttft_approximation_seconds": None,
                "total_latency_seconds": 5.5,
                "tokens_per_second": 8.0,
                "generated_tokens": 40,
            },
        }
    )  # Simulate successful non-streaming inference

    return engine  # Return the isolated test engine

@pytest.fixture
def prompt():

    return BenchmarkPrompt(
        prompt_id="TEST001",
        category="factual",
        text="Define artificial intelligence.",
    )  # Provide a standardized test prompt

def test_odd_execution_order():

    assert StreamingComparison.execution_order(1) == ("streaming", "non_streaming")  # Verify odd pair order

def test_even_execution_order():

    assert StreamingComparison.execution_order(2) == ("non_streaming", "streaming")  # Verify even pair order

def test_invalid_pair_number():

    with pytest.raises(ValueError):  # Verify invalid pair rejection

        StreamingComparison.execution_order(0)  # Supply an invalid pair number

def test_shared_experiment_identity(benchmark):

    assert benchmark.streaming.experiment_id == benchmark.experiment_id  # Verify streaming identity

    assert benchmark.non_streaming.experiment_id == benchmark.experiment_id  # Verify non-streaming identity

def test_streaming_normalization():

    record = {
        "success": True,
        "metrics": {
            "ttft_approximation_seconds": 0.8,
            "total_latency_seconds": 5.0,
        },
    }  # Define a streaming observation

    result = StreamingComparison.normalize_record(record, "streaming")  # Normalize streaming metrics

    assert result["metrics"]["client_first_text_seconds"] == 0.8  # Verify first-text availability

    assert "client_first_text_seconds" not in record["metrics"]  # Verify original metric preservation

def test_non_streaming_normalization():

    record = {
        "success": True,
        "metrics": {
            "total_latency_seconds": 6.0,
        },
    }  # Define a non-streaming observation

    result = StreamingComparison.normalize_record(record, "non_streaming")  # Normalize non-streaming metrics

    assert result["metrics"]["client_first_text_seconds"] == 6.0  # Verify complete-response availability

    assert result["metrics"]["ttft_approximation_seconds"] is None  # Verify unavailable TTFT

def test_failed_record_normalization():

    record = {"success": False, "metrics": None}  # Define a failed observation

    result = StreamingComparison.normalize_record(record, "streaming")  # Normalize the failed observation

    assert result["success"] is False  # Preserve failure status

    assert result["metrics"] is None  # Avoid fabricating metrics

def test_invalid_inference_mode():

    with pytest.raises(ValueError):  # Verify invalid inference mode rejection

        StreamingComparison.normalize_record({}, "invalid")  # Supply an unsupported mode

def test_successful_condition(benchmark, prompt):

    result = asyncio.run(
        benchmark.run_condition(prompt, 1, 1, "streaming", 1)
    )  # Execute a mocked streaming condition

    assert result["success"] is True  # Verify successful inference

    assert result["eligible_for_comparison"] is True  # Verify warm comparison eligibility

    assert result["request_attempted"] is True  # Verify request attempt tracking

def test_cold_model_rejection(benchmark, prompt):

    benchmark.residency.is_loaded.return_value = False  # Simulate an unloaded model

    result = asyncio.run(
        benchmark.run_condition(prompt, 1, 1, "streaming", 1)
    )  # Attempt a controlled warm inference

    assert result["success"] is False  # Verify cold request rejection

    assert result["request_attempted"] is False  # Verify inference was not attempted

    assert result["eligible_for_comparison"] is False  # Verify research exclusion

    benchmark.streaming.run_single.assert_not_awaited()  # Verify no cold inference occurred

def test_post_inference_residency_failure(benchmark, prompt):

    benchmark.residency.is_loaded.side_effect = [True, False]  # Simulate model unloading during the observation

    result = asyncio.run(
        benchmark.run_condition(prompt, 1, 1, "streaming", 1)
    )  # Execute the mocked inference

    assert result["success"] is True  # Preserve successful inference

    assert result["eligible_for_comparison"] is False  # Exclude unverified warm conditions

    assert result["metrics"] is not None  # Preserve original research measurements

def test_residency_verification_error(benchmark, prompt):

    benchmark.residency.is_loaded.side_effect = [
        True,
        RuntimeError("Residency unavailable"),
    ]  # Simulate a post-inference verification failure

    result = asyncio.run(
        benchmark.run_condition(prompt, 1, 1, "streaming", 1)
    )  # Execute the mocked inference

    assert result["success"] is True  # Preserve the successful inference

    assert result["eligible_for_comparison"] is False  # Exclude unverifiable residency

    assert result["residency_error"] == "Residency unavailable"  # Preserve the verification error

def test_complete_comparison(benchmark, prompt):

    results = asyncio.run(benchmark.run([prompt]))  # Execute two matched experiment pairs

    assert len(results) == 4  # Verify four recorded observations

    assert all(record["eligible_for_comparison"] for record in results)  # Verify all observations are eligible

    assert len(matched_pairs(results)) == 2  # Verify two complete matched pairs

    assert all(record["experiment_id"] == benchmark.experiment_id for record in results)  # Verify shared experiment identity

def test_counterbalanced_observations(benchmark, prompt):

    results = asyncio.run(benchmark.run([prompt]))  # Execute the counterbalanced experiment

    modes = [record["inference_mode"] for record in results]  # Extract the observed execution sequence

    assert modes == [
        "streaming",
        "non_streaming",
        "non_streaming",
        "streaming",
    ]  # Verify the counterbalanced sequence

def test_empty_prompt_dataset(benchmark):

    with pytest.raises(ValueError):  # Verify empty dataset rejection

        asyncio.run(benchmark.run([]))  # Supply an empty prompt collection

def test_duplicate_prompt_identifiers(benchmark, prompt):

    with pytest.raises(ValueError):  # Verify duplicate prompt rejection

        asyncio.run(benchmark.run([prompt, prompt]))  # Supply duplicate prompt identifiers

def test_failed_inference_preserved(benchmark, prompt):

    benchmark.streaming.run_single.return_value = {
        "success": False,
        "metrics": None,
        "error_type": "TimeoutError",
        "error_message": "Simulated timeout",
    }  # Simulate streaming inference failure

    results = asyncio.run(benchmark.run([prompt]))  # Execute the comparison with failed observations

    assert len(results) == 4  # Verify no planned observations were discarded

    assert sum(record["success"] for record in results) == 2  # Verify two successful non-streaming observations

    assert matched_pairs(results) == []  # Exclude incomplete matched pairs

def test_descriptive_comparison(benchmark, prompt):

    results = asyncio.run(benchmark.run([prompt]))  # Execute mocked paired inference

    pairs = matched_pairs(results)  # Retrieve complete matched pairs

    means = compare_metric(pairs, "client_first_text_seconds")  # Calculate comparable first-text means

    assert means == (0.5, 5.5)  # Verify the expected descriptive comparison

def test_missing_metric_comparison(benchmark, prompt):

    results = asyncio.run(benchmark.run([prompt]))  # Execute mocked paired inference

    pairs = matched_pairs(results)  # Retrieve complete matched pairs

    assert compare_metric(pairs, "missing_metric") is None  # Verify unavailable metrics are not fabricated

def test_duplicate_pair_observation(benchmark, prompt):

    results = asyncio.run(benchmark.run([prompt]))  # Execute mocked paired inference

    with pytest.raises(ValueError):  # Verify duplicate observation rejection

        matched_pairs(results + [results[0]])  # Supply a duplicated research observation