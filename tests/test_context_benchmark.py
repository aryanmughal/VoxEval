
import asyncio  # Import asynchronous execution
import hashlib  # Import dataset checksum calculation
import json  # Import structured JSON processing

from unittest.mock import AsyncMock  # Import mocked asynchronous services
from uuid import uuid4  # Import unique dataset identifiers

import pytest  # Import automated testing support

from backend.app.schemas.streaming import StreamChunkEvent, StreamCompletionEvent  # Import streaming event schemas
from benchmarks.context_benchmark import ContextBenchmark  # Import context benchmark functionality
from benchmarks.context_config import ContextBenchmarkConfig  # Import research configuration


@pytest.fixture
def benchmark():

    config = ContextBenchmarkConfig(
        repetitions=1
    )  # Create a lightweight test configuration

    return ContextBenchmark(config)  # Initialize an independent benchmark


def make_record(benchmark, planned=None, dataset_id="test-dataset", index=1):

    planned = planned or benchmark.generator.build_schedule()[0]  # Select a planned context observation

    candidate = benchmark.generator.generate(
        planned["target_tokens"],
        seed=planned["seed"],
    )  # Generate a deterministic candidate

    candidate["actual_prompt_tokens"] = planned["target_tokens"]  # Simulate a successful calibration measurement

    return {
        **planned,
        "dataset_id": dataset_id,
        "observation_number": index,
        "calibration": {
            "success": True,
            "candidate": candidate,
        },
    }  # Construct a prepared research observation


def make_dataset(benchmark, tmp_path):

    dataset_id = str(uuid4())  # Generate a unique dataset identity

    directory = tmp_path / dataset_id  # Define an isolated dataset directory

    directory.mkdir()  # Create the temporary directory

    records = [
        make_record(benchmark, planned, dataset_id, index)
        for index, planned in enumerate(
            benchmark.generator.build_schedule(),
            start=1,
        )
    ]  # Construct the complete prepared dataset

    dataset = {
        "dataset_id": dataset_id,
        "dataset_status": "completed",
        "configuration": benchmark.config.model_dump(mode="json"),
        "observations": records,
    }  # Assemble a valid test dataset

    raw = json.dumps(dataset).encode("utf-8")  # Serialize the test dataset

    (directory / "prepared_contexts.json").write_bytes(
        raw
    )  # Save the temporary dataset

    (directory / "sha256.txt").write_text(
        hashlib.sha256(raw).hexdigest(),
        encoding="utf-8",
    )  # Save the dataset checksum

    return directory  # Return the isolated dataset directory


def test_correct_answer(benchmark):

    assert benchmark.answer_is_correct("Paris") is True  # Verify exact answer correctness


def test_normalized_answer(benchmark):

    assert benchmark.answer_is_correct(" PARIS. ") is True  # Verify answer normalization


def test_incorrect_answer(benchmark):

    assert benchmark.answer_is_correct("London") is False  # Reject an incorrect answer


def test_extra_answer_content(benchmark):

    assert benchmark.answer_is_correct("The answer is Paris.") is False  # Enforce the fixed-answer format


def test_valid_prepared_record(benchmark):

    benchmark.validate_prepared_record(
        make_record(benchmark)
    )  # Verify a valid prepared context


def test_unsuccessful_calibration(benchmark):

    record = make_record(benchmark)  # Construct a prepared observation

    record["calibration"]["success"] = False  # Simulate unsuccessful preparation

    with pytest.raises(ValueError):

        benchmark.validate_prepared_record(record)  # Reject unsuccessful calibration


def test_modified_context_hash(benchmark):

    record = make_record(benchmark)  # Construct a prepared observation

    record["calibration"]["candidate"]["context_hash"] = "invalid"  # Simulate modified prompt identity

    with pytest.raises(ValueError):

        benchmark.validate_prepared_record(record)  # Reject the modified context hash


def test_modified_messages(benchmark):

    record = make_record(benchmark)  # Construct a prepared observation

    record["calibration"]["candidate"]["messages"][0]["content"] = "Modified"  # Simulate changed system instructions

    with pytest.raises(ValueError):

        benchmark.validate_prepared_record(record)  # Reject modified message content


def test_invalid_calibration_tokens(benchmark):

    record = make_record(benchmark)  # Construct a prepared observation

    record["calibration"]["candidate"]["actual_prompt_tokens"] = 1  # Simulate an invalid calibration measurement

    with pytest.raises(ValueError):

        benchmark.validate_prepared_record(record)  # Reject out-of-tolerance calibration


def test_valid_dataset(benchmark, tmp_path):

    directory = make_dataset(benchmark, tmp_path)  # Create a complete test dataset

    result = benchmark.load_prepared_dataset(directory)  # Validate the prepared dataset

    assert len(result["observations"]) == 5  # Verify the expected observation count

    assert len(result["verified_sha256"]) == 64  # Verify the checksum length


def test_invalid_dataset_checksum(benchmark, tmp_path):

    directory = make_dataset(benchmark, tmp_path)  # Create a valid test dataset

    (directory / "sha256.txt").write_text(
        "invalid",
        encoding="utf-8",
    )  # Simulate a modified checksum

    with pytest.raises(ValueError):

        benchmark.load_prepared_dataset(directory)  # Reject the invalid dataset checksum


def mock_stream(benchmark, actual_tokens, answer="Paris"):

    captured = {}  # Initialize captured inference parameters

    async def stream_chat(**kwargs):

        captured.update(kwargs)  # Preserve supplied inference configuration

        yield StreamChunkEvent(
            content=answer,
            chunk_index=1,
            elapsed_seconds=0.5,
        )  # Simulate the first text chunk

        yield StreamCompletionEvent(
            model=benchmark.config.model,
            response=answer,
            chunk_count=1,
            ttft_approximation_seconds=0.5,
            total_latency_seconds=1.0,
            completion_reason="stop",
            raw_metrics={
                "prompt_eval_count": actual_tokens,
                "eval_count": 1,
                "eval_duration": 500000000,
                "prompt_eval_duration": 200000000,
                "total_duration": 900000000,
                "load_duration": 10000000,
            },
        )  # Simulate final inference completion

    benchmark.stream_service.stream_chat = stream_chat  # Replace live inference with a mocked stream

    benchmark.residency = AsyncMock()  # Replace live model residency verification

    benchmark.residency.is_loaded.return_value = True  # Simulate a resident model

    return captured  # Return captured inference configuration


def test_successful_inference(benchmark):

    record = make_record(benchmark)  # Generate a valid prepared observation

    captured = mock_stream(
        benchmark,
        record["target_tokens"],
    )  # Simulate successful inference

    result = asyncio.run(
        benchmark.run_single(record)
    )  # Execute the mocked benchmark

    assert result["success"] is True  # Verify successful inference

    assert result["eligible_for_analysis"] is True  # Verify performance eligibility

    assert result["answer_correct"] is True  # Verify answer correctness

    assert captured["num_ctx"] == 4096  # Verify explicit context configuration


def test_measured_tokens_outside_tolerance(benchmark):

    record = make_record(benchmark)  # Generate a prepared observation

    mock_stream(benchmark, 1)  # Simulate an unexpected measured context length

    result = asyncio.run(
        benchmark.run_single(record)
    )  # Execute the mocked benchmark

    assert result["success"] is True  # Preserve successful inference

    assert result["eligible_for_analysis"] is False  # Exclude invalid performance conditions

    assert result["within_token_tolerance"] is False  # Verify token tolerance failure


def test_incorrect_answer_preserved(benchmark):

    record = make_record(benchmark)  # Generate a prepared observation

    mock_stream(
        benchmark,
        record["target_tokens"],
        answer="London",
    )  # Simulate an incorrect generated answer

    result = asyncio.run(
        benchmark.run_single(record)
    )  # Execute the mocked benchmark

    assert result["answer_correct"] is False  # Preserve answer failure

    assert result["eligible_for_analysis"] is True  # Retain valid performance measurements


def test_nonresident_model(benchmark):

    record = make_record(benchmark)  # Generate a prepared observation

    benchmark.residency = AsyncMock()  # Replace model residency verification

    benchmark.residency.is_loaded.return_value = False  # Simulate an unloaded model

    result = asyncio.run(
        benchmark.run_single(record)
    )  # Execute the benchmark under invalid residency conditions

    assert result["success"] is False  # Reject the inference condition

    assert result["request_attempted"] is False  # Verify no inference request was submitted

    assert result["eligible_for_analysis"] is False  # Exclude the unsuccessful observation
