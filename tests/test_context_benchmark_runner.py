
import json  # Import structured JSON processing

from scripts.run_context_benchmark import (
    save_checkpoint,
    summarize_observations,
    failed_observation,
)  # Import benchmark runner functionality


def test_empty_summary():

    result = summarize_observations([])  # Summarize an empty experiment

    assert result["recorded_observations"] == 0  # Verify no recorded observations

    assert result["successful_observations"] == 0  # Verify no successful observations

    assert result["answer_accuracy_percent"] is None  # Avoid undefined accuracy calculations


def test_successful_summary():

    records = [
        {
            "success": True,
            "eligible_for_analysis": True,
            "answer_correct": True,
            "request_attempted": True,
        }
    ]  # Construct a successful research observation

    result = summarize_observations(records)  # Calculate the experiment summary

    assert result["successful_observations"] == 1  # Verify successful observation counting

    assert result["eligible_observations"] == 1  # Verify eligibility counting

    assert result["answer_accuracy_percent"] == 100.0  # Verify perfect answer accuracy


def test_mixed_summary():

    records = [
        {
            "success": True,
            "eligible_for_analysis": True,
            "answer_correct": True,
            "request_attempted": True,
        },
        {
            "success": True,
            "eligible_for_analysis": False,
            "answer_correct": False,
            "request_attempted": True,
        },
        {
            "success": False,
            "eligible_for_analysis": False,
            "answer_correct": None,
            "request_attempted": False,
        },
    ]  # Construct mixed successful and unsuccessful observations

    result = summarize_observations(records)  # Calculate the mixed experiment summary

    assert result["recorded_observations"] == 3  # Verify complete observation counting

    assert result["attempted_observations"] == 2  # Verify inference attempt counting

    assert result["successful_observations"] == 2  # Verify successful inference counting

    assert result["eligible_observations"] == 1  # Verify eligible observation counting

    assert result["answer_accuracy_percent"] == 50.0  # Verify answer accuracy calculation


def test_checkpoint_creation(tmp_path):

    path = tmp_path / "benchmark.json"  # Define an isolated checkpoint path

    data = {"experiment_status": "running"}  # Define an initial experiment state

    save_checkpoint(path, data)  # Save the initial checkpoint

    assert json.loads(
        path.read_text(encoding="utf-8")
    ) == data  # Verify checkpoint content


def test_checkpoint_replacement(tmp_path):

    path = tmp_path / "benchmark.json"  # Define an isolated checkpoint path

    save_checkpoint(
        path,
        {"observations": []},
    )  # Save an empty experiment checkpoint

    updated = {
        "observations": [{"success": True}]
    }  # Define an updated experiment state

    save_checkpoint(path, updated)  # Replace the previous checkpoint

    assert json.loads(
        path.read_text(encoding="utf-8")
    ) == updated  # Verify updated checkpoint content

    assert not path.with_suffix(".tmp").exists()  # Verify temporary file cleanup


def test_failed_observation():

    class FakeBenchmark:

        experiment_id = "test-experiment"  # Define a synthetic experiment identity

    prepared = {
        "dataset_id": "test-dataset",
        "observation_number": 1,
        "repetition": 1,
        "order_position": 1,
        "seed": 42,
        "target_tokens": 128,
    }  # Define a synthetic prepared context

    record = failed_observation(
        FakeBenchmark(),
        prepared,
        RuntimeError("Simulated failure"),
    )  # Construct an unsuccessful observation

    assert record["success"] is False  # Verify unsuccessful inference status

    assert record["eligible_for_analysis"] is False  # Verify analysis exclusion

    assert record["error_type"] == "RuntimeError"  # Verify error classification

    assert record["error_message"] == "Simulated failure"  # Verify error provenance

    assert record["metrics"] is None  # Prevent fabricated performance metrics

    assert record["request_attempted"] is None  # Preserve uncertainty about request submission
