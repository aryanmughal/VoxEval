
import json  # Import JSON serialization validation

import pytest  # Import automated testing support

from benchmarks.comparison_analysis import comparison_analysis as analysis  # Import the comparative statistical engine
from benchmarks.comparison_analysis import PRIMARY_METRIC  # Import the primary research metric

def make_pairs(stream_values, non_stream_values):

    pairs = []  # Initialize synthetic matched observations

    for index, (stream, non_stream) in enumerate(
        zip(stream_values, non_stream_values),
        start=1,
    ):

        common = {
            "experiment_id": "TEST-EXPERIMENT",
            "pair_number": index,
            "prompt_id": "P001",
            "repetition": index,
            "success": True,
            "eligible_for_comparison": True,
        }  # Define shared experimental conditions

        streaming = {
            **common,
            "inference_mode": "streaming",
            "metrics": {PRIMARY_METRIC: stream},
        }  # Create a synthetic streaming observation

        non_streaming = {
            **common,
            "inference_mode": "non_streaming",
            "metrics": {PRIMARY_METRIC: non_stream},
        }  # Create a synthetic non-streaming observation

        pairs.append((streaming, non_streaming))  # Preserve the matched observations

    return pairs  # Return the synthetic test dataset

def test_primary_metric():

    report = analysis.analyze(make_pairs([1, 2, 3], [5, 7, 9]))  # Analyze synthetic observations

    assert report["primary_metric"] == PRIMARY_METRIC  # Verify primary outcome identification

def test_pair_count():

    report = analysis.analyze(make_pairs([1, 2, 3], [5, 7, 9]))  # Analyze three matched pairs

    assert report["complete_pair_count"] == 3  # Verify the matched sample size

def test_mean_difference():

    report = analysis.analyze(make_pairs([1, 2, 3], [5, 7, 9]))  # Calculate paired statistics

    paired = report["metrics"][PRIMARY_METRIC]["paired_analysis"]  # Retrieve paired results

    assert paired["mean_difference"] == 5  # Verify non-streaming minus streaming

def test_confidence_interval():

    report = analysis.analyze(make_pairs([1, 2, 3], [5, 7, 9]))  # Calculate estimation uncertainty

    paired = report["metrics"][PRIMARY_METRIC]["paired_analysis"]  # Retrieve paired statistics

    assert paired["difference_summary"]["confidence_interval_95"] is not None  # Verify confidence interval availability

def test_wilcoxon():

    report = analysis.analyze(make_pairs([1, 2, 3], [5, 7, 9]))  # Execute the signed-rank test

    result = report["metrics"][PRIMARY_METRIC]  # Retrieve the primary metric

    assert result["wilcoxon_p_value"] == pytest.approx(0.25)  # Verify the expected probability

def test_effect_size():

    report = analysis.analyze(make_pairs([1, 2, 3], [5, 7, 9]))  # Calculate the standardized effect

    paired = report["metrics"][PRIMARY_METRIC]["paired_analysis"]  # Retrieve paired statistics

    assert paired["cohens_dz"] == pytest.approx(5.0)  # Verify the expected effect size

def test_holm_correction():

    result = analysis.holm_correction(
        {"a": 0.01, "b": 0.04, "c": 0.03}
    )  # Apply multiple-testing correction

    assert result == pytest.approx(
        {"a": 0.03, "b": 0.06, "c": 0.06}
    )  # Verify corrected probabilities

def test_holm_missing_probability():

    result = analysis.holm_correction(
        {"a": 0.02, "b": None}
    )  # Preserve an unavailable hypothesis

    assert result["a"] == pytest.approx(0.04)  # Verify conservative family correction

    assert result["b"] is None  # Verify unavailable probability preservation

def test_holm_invalid_probability():

    with pytest.raises(ValueError):  # Verify probability validation

        analysis.holm_correction({"a": 1.5})  # Submit an invalid probability

def test_missing_metric():

    report = analysis.analyze(make_pairs([1, 2], [5, 7]))  # Analyze incomplete metric coverage

    result = report["metrics"]["tokens_per_second"]  # Retrieve an unavailable metric

    assert result["pair_count"] == 0  # Verify missing measurements are excluded

    assert result["paired_analysis"] is None  # Avoid fabricated statistics

def test_nonfinite_measurement():

    report = analysis.analyze(
        make_pairs([1, float("nan"), 3], [5, 7, 9])
    )  # Analyze a dataset containing an invalid measurement

    result = report["metrics"][PRIMARY_METRIC]  # Retrieve the primary outcome

    assert result["pair_count"] == 2  # Verify metric-specific exclusion

    assert result["excluded_pair_numbers"] == [2]  # Verify exclusion provenance

def test_single_pair():

    report = analysis.analyze(make_pairs([1], [5]))  # Analyze an insufficient sample

    result = report["metrics"][PRIMARY_METRIC]  # Retrieve the primary outcome

    assert result["paired_analysis"] is None  # Verify unsupported inference is omitted

def test_identical_pairs():

    report = analysis.analyze(make_pairs([1, 2, 3], [1, 2, 3]))  # Analyze identical observations

    result = report["metrics"][PRIMARY_METRIC]  # Retrieve the primary outcome

    assert result["wilcoxon_p_value"] is None  # Preserve undefined signed-rank inference

    assert result["paired_analysis"]["cohens_dz"] is None  # Preserve undefined effect size

def test_duplicate_pair():

    pairs = make_pairs([1, 2], [5, 7])  # Create matched observations

    with pytest.raises(ValueError):  # Verify duplicate rejection

        analysis.analyze(pairs + [pairs[0]])  # Submit a duplicate pair

def test_prompt_mismatch():

    pairs = make_pairs([1, 2], [5, 7])  # Create matched observations

    pairs[0][1]["prompt_id"] = "DIFFERENT"  # Introduce a prompt mismatch

    with pytest.raises(ValueError):  # Verify mismatched pair rejection

        analysis.analyze(pairs)  # Submit invalid experimental pairing

def test_experiment_mismatch():

    pairs = make_pairs([1, 2], [5, 7])  # Create matched observations

    pairs[0][1]["experiment_id"] = "OTHER"  # Introduce a provenance mismatch

    with pytest.raises(ValueError):  # Verify experiment identity validation

        analysis.analyze(pairs)  # Submit mismatched experiment observations

def test_ineligible_pair():

    pairs = make_pairs([1, 2], [5, 7])  # Create matched observations

    pairs[0][0]["eligible_for_comparison"] = False  # Mark an observation as ineligible

    with pytest.raises(ValueError):  # Verify research eligibility enforcement

        analysis.analyze(pairs)  # Submit an ineligible pair

def test_invalid_alpha():

    with pytest.raises(ValueError):  # Verify significance threshold validation

        analysis.analyze([], alpha=1.5)  # Submit an invalid threshold

def test_empty_dataset():

    report = analysis.analyze([])  # Analyze an empty matched dataset

    assert report["complete_pair_count"] == 0  # Verify empty dataset handling

def test_json_serialization():

    report = analysis.analyze(make_pairs([1, 2, 3], [5, 7, 9]))  # Generate a structured report

    serialized = json.dumps(report, allow_nan=False)  # Verify strict JSON compatibility

    assert json.loads(serialized) == report  # Verify successful serialization round-trip