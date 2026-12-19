
import pytest  # Import the automated testing framework

from backend.app.schemas.streaming import (
    StreamChunkEvent,
    StreamCompletionEvent,
)  # Import structured streaming events

from backend.app.services.streaming_metrics_service import (
    StreamingMetricsService,
)  # Import the research metrics processor


@pytest.fixture  # Create a reusable controlled research experiment
def sample_stream():

    chunks = [
        StreamChunkEvent(content="Hello", chunk_index=1, elapsed_seconds=1.0),
        StreamChunkEvent(content=" VoxEval", chunk_index=2, elapsed_seconds=1.2),
        StreamChunkEvent(content=" AI", chunk_index=3, elapsed_seconds=1.5),
    ]  # Create three simulated text chunks with known arrival timestamps

    completion = StreamCompletionEvent(
        model="qwen2.5:3b",
        response="Hello VoxEval AI",
        chunk_count=3,
        ttft_approximation_seconds=1.0,
        total_latency_seconds=2.0,
        completion_reason="stop",
        raw_metrics={
            "total_duration": 1_800_000_000,
            "load_duration": 100_000_000,
            "prompt_eval_count": 20,
            "prompt_eval_duration": 500_000_000,
            "eval_count": 10,
            "eval_duration": 1_000_000_000,
        },
    )  # Create a completion event with known research measurements

    return chunks, completion  # Return the controlled streaming experiment


def test_nanoseconds_conversion():

    assert StreamingMetricsService.nanoseconds_to_seconds(
        1_500_000_000
    ) == 1.5  # Verify nanosecond-to-second conversion


def test_missing_duration():

    assert StreamingMetricsService.nanoseconds_to_seconds(
        None
    ) is None  # Verify missing measurements remain unavailable


def test_negative_duration():

    with pytest.raises(ValueError):  # Expect invalid duration rejection

        StreamingMetricsService.nanoseconds_to_seconds(-100)  # Submit a negative duration


def test_invalid_token_count():

    with pytest.raises(ValueError):  # Expect invalid token count rejection

        StreamingMetricsService.validate_token_count(-1)  # Submit a negative token count


def test_percentile_calculation():

    result = StreamingMetricsService.percentile(
        [0.1, 0.2, 0.3, 0.4], 95
    )  # Calculate the interpolated 95th percentile

    assert result == pytest.approx(0.385)  # Verify the expected percentile


def test_empty_percentile():

    assert StreamingMetricsService.percentile(
        [], 95
    ) is None  # Verify that empty measurements produce no percentile


def test_generation_throughput(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.tokens_per_second == pytest.approx(10.0)  # Verify generated tokens per second


def test_mean_inter_chunk_latency(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.mean_inter_chunk_seconds == pytest.approx(0.25)  # Verify mean inter-chunk latency


def test_median_inter_chunk_latency(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.median_inter_chunk_seconds == pytest.approx(0.25)  # Verify median inter-chunk latency


def test_p95_inter_chunk_latency(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.p95_inter_chunk_seconds == pytest.approx(0.295)  # Verify the interpolated P95 interval


def test_max_inter_chunk_latency(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.max_inter_chunk_seconds == pytest.approx(0.3)  # Verify the maximum interval


def test_client_server_duration_difference(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.client_server_duration_difference_seconds == pytest.approx(0.2)  # Verify the signed timing difference


def test_normal_completion(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.response_truncated is False  # Verify normal completion detection


def test_truncated_completion(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    completion.completion_reason = "length"  # Simulate token-limit termination

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.response_truncated is True  # Verify truncation detection


def test_unknown_completion_reason(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    completion.completion_reason = "unknown"  # Simulate an unavailable termination reason

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.response_truncated is None  # Verify that unknown truncation status is preserved


def test_chunk_count_mismatch(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    completion.chunk_count = 4  # Introduce an inconsistent chunk count

    with pytest.raises(ValueError, match="chunk count mismatch"):  # Expect inconsistent data rejection

        StreamingMetricsService().calculate(chunks, completion)  # Process the invalid experiment


def test_response_reconstruction_mismatch(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    completion.response = "Incorrect response"  # Introduce inconsistent response content

    with pytest.raises(ValueError, match="reconstruction mismatch"):  # Expect response mismatch rejection

        StreamingMetricsService().calculate(chunks, completion)  # Process the invalid experiment


def test_single_chunk_statistics(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    chunks = chunks[:1]  # Retain only the first text chunk

    completion.chunk_count = 1  # Update the reported chunk count

    completion.response = chunks[0].content  # Update the completed response

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate research metrics

    assert metrics.inter_chunk_samples == 0  # Verify that no intervals exist

    assert metrics.mean_inter_chunk_seconds is None  # Verify that mean latency is unavailable

    assert metrics.p95_inter_chunk_seconds is None  # Verify that P95 latency is unavailable


def test_missing_raw_metrics(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    completion.raw_metrics = {}  # Simulate missing server-side measurements

    metrics = StreamingMetricsService().calculate(chunks, completion)  # Calculate available research metrics

    assert metrics.generated_tokens is None  # Verify that missing tokens are not recorded as zero

    assert metrics.tokens_per_second is None  # Verify that unavailable throughput is preserved

    assert metrics.mean_inter_chunk_seconds is not None  # Verify that client-side statistics remain available


def test_non_chronological_timestamps(sample_stream):

    chunks, completion = sample_stream  # Retrieve the controlled experiment

    chunks[2].elapsed_seconds = 1.1  # Introduce a reversed arrival timestamp

    with pytest.raises(ValueError, match="not chronological"):  # Expect invalid timestamp rejection

        StreamingMetricsService().calculate(chunks, completion)  # Process the invalid experiment
