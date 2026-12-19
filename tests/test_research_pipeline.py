
import asyncio  # Import asynchronous test execution

from unittest.mock import AsyncMock  # Import asynchronous dependency mocking
from uuid import uuid4  # Import unique test experiment identifiers

import pytest  # Import automated testing support

from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import benchmark configuration
from benchmarks.research_pipeline import ResearchPipeline  # Import the automatic research pipeline
from benchmarks.research_exporter import ResearchExporter  # Import isolated dataset export support


def observation(pair, condition, latency, success=True):  # Generate synthetic software test observations

    return {
        "pair_number": pair,
        "condition": condition,
        "success": success,
        "metrics": {
            "ttft_approximation_seconds": latency,
            "total_latency_seconds": latency + 1 if latency is not None else None,
        },
    }  # Return a deterministic test observation


@pytest.fixture
def pipeline(tmp_path):  # Create an isolated research pipeline

    return ResearchPipeline(
        exporter=ResearchExporter(tmp_path)
    )  # Prevent tests from modifying actual research datasets


@pytest.fixture
def records():  # Create matched synthetic experimental observations

    return [
        observation(1, "cold", 10.0),
        observation(1, "warm", 2.0),
        observation(2, "cold", 12.0),
        observation(2, "warm", 3.0),
    ]  # Return two complete synthetic experiment pairs


def test_complete_pairs(pipeline, records):  # Verify complete experiment pair identification

    result = pipeline.analyze(records)  # Analyze the matched test observations

    assert result["complete_successful_pairs"] == 2  # Verify both pairs were identified


def test_paired_mean_difference(pipeline, records):  # Verify matched statistical calculations

    result = pipeline.analyze(records)  # Analyze the synthetic observations

    metric = result["metrics"]["ttft_approximation_seconds"]  # Retrieve first-text latency statistics

    assert metric["paired_analysis"]["mean_difference"] == 8.5  # Verify the actual paired mean difference


def test_failed_pair_exclusion(pipeline, records):  # Verify failed inference exclusion

    records[3]["success"] = False  # Mark one warm observation as unsuccessful

    result = pipeline.analyze(records)  # Analyze the remaining successful observations

    assert result["complete_successful_pairs"] == 1  # Verify the incomplete pair was excluded


def test_missing_metric_exclusion(pipeline, records):  # Verify metric-specific paired exclusion

    records[3]["metrics"]["ttft_approximation_seconds"] = None  # Remove one first-text measurement

    result = pipeline.analyze(records)  # Analyze the available measurements

    metric = result["metrics"]["ttft_approximation_seconds"]  # Retrieve first-text latency statistics

    assert metric["pair_count"] == 1  # Verify only the complete metric pair was included


def test_single_pair_statistics(pipeline, records):  # Verify insufficient sample handling

    result = pipeline.analyze(records[:2])  # Analyze a single complete pair

    metric = result["metrics"]["ttft_approximation_seconds"]  # Retrieve first-text latency statistics

    assert metric["paired_analysis"] is None  # Verify unsupported hypothesis testing was not performed

    assert metric["cold"]["mean"] == 10.0  # Verify descriptive statistics remain available


def test_missing_observation_record(pipeline, records):  # Verify explicit missing observation preservation

    result = pipeline.complete_observations(records[:3], 2)  # Complete the planned experiment dataset

    assert len(result) == 4  # Verify every planned condition is represented

    assert result[3]["success"] is False  # Verify the missing condition is unsuccessful

    assert result[3]["error_type"] == "MissingObservation"  # Verify the missing observation classification


def test_duplicate_observation(pipeline, records):  # Verify duplicate sample rejection

    with pytest.raises(ValueError):  # Expect an invalid dataset error

        pipeline.complete_observations(records + [records[0]], 2)  # Submit a duplicate observation


def test_invalid_condition(pipeline):  # Verify experimental condition validation

    with pytest.raises(ValueError):  # Expect an invalid condition error

        pipeline.complete_observations(
            [observation(1, "unknown", 10.0)],
            1,
        )  # Submit an unsupported condition


def test_invalid_pair_number(pipeline):  # Verify experiment pair validation

    with pytest.raises(ValueError):  # Expect an invalid pair identifier error

        pipeline.complete_observations(
            [observation(3, "cold", 10.0)],
            2,
        )  # Submit an out-of-range experiment pair


def test_nonfinite_measurements(pipeline):  # Verify numerical research data validation

    assert pipeline.valid_number(float("nan")) is False  # Reject undefined numerical values

    assert pipeline.valid_number(float("inf")) is False  # Reject infinite numerical values

    assert pipeline.valid_number(True) is False  # Reject Boolean values

    assert pipeline.valid_number(2.5) is True  # Accept finite numerical values


def test_all_failed_observations(pipeline):  # Verify complete inference failure handling

    records = pipeline.complete_observations([], 2)  # Represent four missing observations

    result = pipeline.analyze(records)  # Analyze the unsuccessful experiment

    assert result["successful_observations"] == 0  # Verify no successful measurements exist

    assert result["complete_successful_pairs"] == 0  # Verify no valid experiment pairs exist

    assert result["unsuccessful_observations"] == 4  # Verify all missing conditions were preserved


def test_live_pipeline_export(pipeline, records, monkeypatch):  # Verify automatic benchmark dataset integration

    config = BenchmarkConfig(
        experiment_name="Pipeline Test",
        model="qwen2.5:3b",
        temperature=0.1,
        max_tokens=128,
        repetitions=2,
        warmup_runs=0,
        cooldown_seconds=1.0,
    )  # Create a controlled synthetic experiment configuration

    prompt = BenchmarkPrompt(
        prompt_id="TEST001",
        category="factual",
        text="Explain artificial intelligence.",
    )  # Create the standardized test prompt

    async def fake_run(self, prompt, results=None):  # Replace live inference with deterministic test data

        results.extend(records)  # Preserve synthetic observations in the external collection

        return results  # Return the synthetic benchmark results

    monkeypatch.setattr(
        "benchmarks.research_pipeline.ColdWarmBenchmark.run",
        fake_run,
    )  # Prevent actual language model execution during automated testing

    monkeypatch.setattr(
        pipeline,
        "get_model_identity",
        AsyncMock(return_value={"digest": "test-digest", "verified": True}),
    )  # Replace external model metadata retrieval

    monkeypatch.setattr(
        pipeline.metadata,
        "collect",
        lambda **kwargs: {"experiment_id": str(uuid4()), **kwargs},
    )  # Replace hardware collection with deterministic test metadata

    result = asyncio.run(
        pipeline.run_cold_warm(config, prompt)
    )  # Execute the complete automatic research pipeline

    assert result["success"] is True  # Verify successful experiment execution

    assert result["integrity"] is True  # Verify generated dataset integrity

    assert len(list(result["directory"].iterdir())) == 5  # Verify all research files were generated

    assert result["statistics"]["complete_successful_pairs"] == 2  # Verify both pairs were analyzed


def test_partial_failure_export(pipeline, records, monkeypatch):  # Verify unexpected benchmark failure preservation

    config = BenchmarkConfig(
        experiment_name="Partial Failure Test",
        model="qwen2.5:3b",
        temperature=0.1,
        max_tokens=128,
        repetitions=2,
        warmup_runs=0,
        cooldown_seconds=1.0,
    )  # Create a controlled test experiment configuration

    prompt = BenchmarkPrompt(
        prompt_id="TEST002",
        category="factual",
        text="Explain machine learning.",
    )  # Create the standardized test prompt

    async def failing_run(self, prompt, results=None):  # Simulate an interrupted benchmark

        results.extend(records[:2])  # Preserve the first completed experiment pair

        raise RuntimeError("Simulated benchmark failure.")  # Simulate an unexpected execution failure

    monkeypatch.setattr(
        "benchmarks.research_pipeline.ColdWarmBenchmark.run",
        failing_run,
    )  # Replace live inference with a controlled failure

    monkeypatch.setattr(
        pipeline,
        "get_model_identity",
        AsyncMock(return_value={"digest": None, "verified": False}),
    )  # Replace external model metadata retrieval

    monkeypatch.setattr(
        pipeline.metadata,
        "collect",
        lambda **kwargs: {"experiment_id": str(uuid4()), **kwargs},
    )  # Replace hardware collection with test metadata

    result = asyncio.run(
        pipeline.run_cold_warm(config, prompt)
    )  # Execute the interrupted research experiment

    assert result["success"] is False  # Verify unsuccessful experiment classification

    assert result["integrity"] is True  # Verify the incomplete experiment dataset remains valid

    assert len(result["observations"]) == 4  # Verify all planned conditions were represented

    assert result["statistics"]["complete_successful_pairs"] == 1  # Verify the completed pair was preserved

    assert result["metadata"]["experiment_status"] == "incomplete"  # Verify incomplete experiment metadata

    assert result["metadata"]["execution_error"]["error_type"] == "RuntimeError"  # Verify the original failure was recorded
