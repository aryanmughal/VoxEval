
import math  # Import mathematical constants

import pytest  # Import automated testing support

from benchmarks.statistical_analysis import statistical_analysis as analysis  # Import the statistical research engine


def test_mean():  # Verify arithmetic mean
    assert analysis.summarize([1, 2, 3, 4, 5])["mean"] == 3  # Validate the expected mean


def test_median():  # Verify median calculation
    assert analysis.summarize([1, 2, 3, 4])["median"] == 2.5  # Validate the expected median


def test_sample_variance():  # Verify sample variance
    assert analysis.summarize([1, 2, 3, 4, 5])["sample_variance"] == 2.5  # Validate sample variance


def test_standard_deviation():  # Verify sample standard deviation
    result = analysis.summarize([1, 2, 3, 4, 5])  # Calculate descriptive statistics
    assert result["sample_standard_deviation"] == pytest.approx(math.sqrt(2.5))  # Validate standard deviation


def test_percentile():  # Verify linear percentile interpolation
    assert analysis.percentile([10, 20, 30, 40, 50], 95) == pytest.approx(48)  # Validate the 95th percentile


def test_percentile_boundaries():  # Verify minimum and maximum percentiles
    assert analysis.percentile([1, 2, 3], 0) == 1  # Verify the minimum
    assert analysis.percentile([1, 2, 3], 100) == 3  # Verify the maximum


def test_invalid_percentile():  # Verify percentile validation
    with pytest.raises(ValueError):  # Expect an invalid percentile error
        analysis.percentile([1, 2, 3], 101)  # Submit an invalid percentile


def test_empty_dataset():  # Verify empty dataset rejection
    with pytest.raises(ValueError):  # Expect a validation error
        analysis.summarize([])  # Submit an empty dataset


def test_nonfinite_values():  # Verify rejection of invalid numerical values
    for value in [float("nan"), float("inf"), float("-inf")]:  # Examine invalid numerical observations
        with pytest.raises(ValueError):  # Expect a validation error
            analysis.summarize([1, value])  # Submit an invalid observation


def test_invalid_type():  # Verify rejection of nonnumeric observations
    with pytest.raises(ValueError):  # Expect a validation error
        analysis.summarize([1, "invalid"])  # Submit an invalid observation type


def test_boolean_rejected():  # Verify boolean values are rejected
    with pytest.raises(ValueError):  # Expect a validation error
        analysis.summarize([True, 2])  # Submit a boolean observation


def test_single_observation():  # Verify single-observation handling
    result = analysis.summarize([5])  # Analyze one observation
    assert result["mean"] == 5  # Verify the mean
    assert result["sample_standard_deviation"] is None  # Verify unavailable sample deviation
    assert result["confidence_interval_95"] is None  # Verify unavailable confidence interval


def test_confidence_interval():  # Verify Student t confidence interval
    result = analysis.confidence_interval([1, 2, 3, 4, 5])  # Calculate the confidence interval
    assert result["lower"] == pytest.approx(1.0367568)  # Verify the lower confidence limit
    assert result["upper"] == pytest.approx(4.9632432)  # Verify the upper confidence limit


def test_interquartile_range():  # Verify quartile calculations
    result = analysis.summarize([1, 2, 3, 4, 5])  # Calculate descriptive statistics
    assert result["interquartile_range"] == 2  # Verify the central measurement spread


def test_coefficient_of_variation():  # Verify relative variability
    result = analysis.summarize([10, 20, 30])  # Analyze a positive dataset
    assert result["coefficient_of_variation_percent"] == pytest.approx(50)  # Verify relative variability


def test_zero_mean_coefficient():  # Verify division-by-zero protection
    result = analysis.summarize([0, 0, 0])  # Analyze a zero-mean dataset
    assert result["coefficient_of_variation_percent"] is None  # Verify undefined relative variability


def test_paired_differences():  # Verify matched experimental differences
    result = analysis.compare_paired([10, 12, 14], [5, 6, 7])  # Analyze matched observations
    assert result["paired_differences"] == [5, 6, 7]  # Verify paired differences
    assert result["mean_difference"] == 6  # Verify mean paired improvement
    assert result["percentage_reduction"] == 50  # Verify percentage reduction
    assert result["latency_ratio"] == 2  # Verify latency ratio


def test_mismatched_pairs():  # Verify paired dataset validation
    with pytest.raises(ValueError):  # Expect a validation error
        analysis.compare_paired([1, 2], [1, 2, 3])  # Submit unmatched datasets


def test_exact_sign_test():  # Verify the exact two-sided sign test
    result = analysis.compare_paired([2, 3, 4, 5, 6], [1, 1, 1, 1, 1])  # Analyze five positive differences
    assert result["exact_sign_test_p_value"] == pytest.approx(0.0625)  # Verify the exact probability


def test_identical_pairs():  # Verify identical experimental observations
    result = analysis.compare_paired([1, 2, 3], [1, 2, 3])  # Analyze identical datasets
    assert result["mean_difference"] == 0  # Verify zero difference
    assert result["ties"] == 3  # Verify unchanged observations
    assert result["cohens_dz"] is None  # Verify undefined standardized effect size
    assert result["paired_t_p_value"] is None  # Verify undefined paired t-test result
