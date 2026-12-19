
import pytest  # Import automated testing support

from benchmarks.context_analysis import (
    ContextAnalysis,
    CONTEXT_METRICS,
    PRIMARY_METRICS,
)  # Import statistical analysis functionality


TARGETS = (128, 256, 512, 1024, 2048)  # Define synthetic context conditions

REPETITIONS = 5  # Define synthetic experimental block count


@pytest.fixture
def engine():

    return ContextAnalysis()  # Initialize an independent analysis engine


@pytest.fixture
def observations():

    records = []  # Initialize synthetic research observations

    for rep in range(1, REPETITIONS + 1):

        for target in TARGETS:

            latency = target / 100 + rep / 10  # Generate deterministic increasing latency

            records.append({
                "experiment_id": "synthetic-experiment",
                "repetition": rep,
                "target_tokens": target,
                "measured_prompt_tokens": target,
                "success": True,
                "eligible_for_analysis": True,
                "answer_correct": True,
                "metrics": {
                    "ttft_approximation_seconds": latency,
                    "prompt_processing_seconds": latency * 0.8,
                    "total_latency_seconds": latency + 0.2,
                    "generation_time_seconds": 0.2,
                    "tokens_per_second": 10.0,
                    "generated_tokens": 2,
                },
            })  # Construct a complete synthetic observation

    return records  # Return all 25 synthetic observations


def test_valid_number(engine):

    assert engine.valid_number(1.5) is True  # Accept a valid positive number

    assert engine.valid_number(0) is True  # Accept zero

    assert engine.valid_number(True) is False  # Reject Boolean values

    assert engine.valid_number(float("nan")) is False  # Reject undefined numbers

    assert engine.valid_number(float("inf")) is False  # Reject infinite numbers

    assert engine.valid_number(-1) is False  # Reject negative measurements


def test_complete_design(engine, observations):

    indexed = engine.validate_observations(
        observations, TARGETS, REPETITIONS
    )  # Validate the complete experimental design

    assert len(indexed) == 25  # Verify all observations are indexed


def test_duplicate_observation(engine, observations):

    observations.append(observations[0])  # Introduce a duplicate observation

    with pytest.raises(ValueError):

        engine.validate_observations(
            observations, TARGETS, REPETITIONS
        )  # Reject duplicate observations


def test_missing_observation(engine, observations):

    observations.pop()  # Remove one experimental observation

    with pytest.raises(ValueError):

        engine.validate_observations(
            observations, TARGETS, REPETITIONS
        )  # Reject incomplete experimental designs


def test_mixed_experiments(engine, observations):

    observations[0]["experiment_id"] = "different-experiment"  # Introduce mixed provenance

    with pytest.raises(ValueError):

        engine.validate_observations(
            observations, TARGETS, REPETITIONS
        )  # Reject mixed experimental identities


def test_group_statistics(engine, observations):

    indexed = engine.validate_observations(
        observations, TARGETS, REPETITIONS
    )  # Validate experimental observations

    groups = engine.summarize_groups(
        indexed,
        TARGETS,
        REPETITIONS,
        "ttft_approximation_seconds",
    )  # Calculate grouped descriptive statistics

    assert groups["128"]["valid_observations"] == 5  # Verify group sample coverage

    assert groups["128"]["statistics"]["mean"] == pytest.approx(1.58)  # Verify the expected group mean


def test_ineligible_observation(engine, observations):

    observations[0]["eligible_for_analysis"] = False  # Simulate an ineligible observation

    value = engine.metric_value(
        observations[0],
        "ttft_approximation_seconds",
    )  # Retrieve the ineligible metric

    assert value is None  # Verify invalid observations are excluded


def test_missing_metric(engine, observations):

    observations[0]["metrics"].pop(
        "ttft_approximation_seconds"
    )  # Remove one metric measurement

    value = engine.metric_value(
        observations[0],
        "ttft_approximation_seconds",
    )  # Retrieve the missing metric

    assert value is None  # Verify missing values are not fabricated


def test_positive_association(engine, observations):

    indexed = engine.validate_observations(
        observations, TARGETS, REPETITIONS
    )  # Validate experimental observations

    result = engine.correlation_and_regression(
        indexed,
        "ttft_approximation_seconds",
    )  # Calculate exploratory association

    assert result["sample_count"] == 25  # Verify sample coverage

    assert result["pearson_r"] > 0.99  # Verify strong positive linear association

    assert result["regression_slope_per_1000_tokens"] == pytest.approx(10.0)  # Verify the known regression slope


def test_constant_metric(engine, observations):

    indexed = engine.validate_observations(
        observations, TARGETS, REPETITIONS
    )  # Validate experimental observations

    result = engine.correlation_and_regression(
        indexed,
        "generated_tokens",
    )  # Analyze a constant output-token count

    assert result["pearson_r"] is None  # Avoid undefined constant-input correlation

    assert result["spearman_rho"] is None  # Avoid undefined rank correlation


def test_friedman_analysis(engine, observations):

    indexed = engine.validate_observations(
        observations, TARGETS, REPETITIONS
    )  # Validate matched experimental blocks

    result = engine.friedman_analysis(
        indexed,
        TARGETS,
        REPETITIONS,
        "ttft_approximation_seconds",
    )  # Execute the repeated-block comparison

    assert result["block_count"] == 5  # Verify complete block coverage

    assert result["statistic"] == pytest.approx(20.0)  # Verify the expected Friedman statistic

    assert result["kendalls_w"] == pytest.approx(1.0)  # Verify perfect ranking consistency


def test_incomplete_block(engine, observations):

    observations[0]["eligible_for_analysis"] = False  # Simulate one ineligible measurement

    indexed = engine.validate_observations(
        observations, TARGETS, REPETITIONS
    )  # Preserve the complete observation design

    result = engine.friedman_analysis(
        indexed,
        TARGETS,
        REPETITIONS,
        "ttft_approximation_seconds",
    )  # Analyze only complete eligible blocks

    assert result["block_count"] == 4  # Verify the incomplete block is excluded

    assert result["complete_blocks"] == [2, 3, 4, 5]  # Verify matched block identity


def test_holm_correction(engine):

    result = engine.holm_correction({
        "a": 0.01,
        "b": 0.03,
        "c": 0.04,
    })  # Apply multiple-testing correction

    assert result["a"] == pytest.approx(0.03)  # Verify the first corrected p-value

    assert result["b"] == pytest.approx(0.06)  # Verify the second corrected p-value

    assert result["c"] == pytest.approx(0.06)  # Verify monotonic correction


def test_sensitivity_analysis(engine, observations):

    indexed = engine.validate_observations(
        observations, TARGETS, REPETITIONS
    )  # Validate the experimental design

    result = engine.sensitivity_analysis(
        indexed,
        TARGETS,
        REPETITIONS,
        "ttft_approximation_seconds",
    )  # Execute leave-one-block-out sensitivity analysis

    assert len(result) == 5  # Verify every block is excluded once

    assert all(
        item["matched_pairs"] == 4
        for item in result
    )  # Verify remaining matched sample coverage


def test_complete_analysis(engine, observations):

    result = engine.analyze(
        observations,
        TARGETS,
        REPETITIONS,
    )  # Execute the complete statistical analysis pipeline

    assert result["observation_count"] == 25  # Verify observation coverage

    assert set(result["metrics"]) == set(CONTEXT_METRICS)  # Verify metric coverage

    assert len(result["primary_metrics"]) == len(PRIMARY_METRICS)  # Verify planned primary comparisons

    assert result["answer_accuracy"]["2048"]["accuracy_percent"] == 100.0  # Verify fixed-task accuracy

    assert result["metrics"]["generated_tokens"]["repeated_block_test"] is None  # Avoid unnecessary constant-output hypothesis testing

def test_reporting_statistics_contract(engine, observations):

    result = engine.analyze(
        observations,
        TARGETS,
        REPETITIONS,
    )  # Execute the complete statistical analysis

    for metric in CONTEXT_METRICS:  # Inspect every supported performance metric

        groups = result["metrics"][metric]["groups"]  # Retrieve grouped statistics

        for group in groups.values():  # Inspect every context level

            summary = group["statistics"]  # Retrieve descriptive statistics

            assert summary is not None  # Verify statistics are available

            for key in ("mean", "median", "minimum", "maximum"):

                assert key in summary  # Verify required reporting dictionary keys

                assert engine.valid_number(summary[key])  # Verify valid numerical measurements

            assert summary["minimum"] <= summary["median"]  # Verify lower statistical boundary

            assert summary["median"] <= summary["maximum"]  # Verify upper statistical boundary