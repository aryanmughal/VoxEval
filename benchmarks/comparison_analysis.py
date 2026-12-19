
import math  # Import numerical validation
import json  # Import structured report serialization

from scipy import stats  # Import scientific statistical tests
from benchmarks.statistical_analysis import statistical_analysis  # Reuse the existing statistical engine


PRIMARY_METRIC = "client_first_text_seconds"  # Define the primary research outcome

COMPARISON_METRICS = (
    PRIMARY_METRIC,
    "total_latency_seconds",
    "server_total_duration_seconds",
    "model_load_time_seconds",
    "prompt_processing_seconds",
    "generation_time_seconds",
    "tokens_per_second",
    "generated_tokens",
)  # Define the evaluated research metrics


class ComparisonAnalysis:  # Define the comparative research analysis engine

    @staticmethod
    def valid_number(value) -> bool:

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0
        )  # Accept only finite nonnegative numerical measurements

    @staticmethod
    def holm_correction(p_values: dict) -> dict:

        adjusted = {key: None for key in p_values}  # Initialize corrected probabilities

        valid = []  # Initialize available hypothesis tests

        for key, value in p_values.items():  # Inspect each hypothesis

            if value is None:  # Preserve unavailable statistical tests
                continue

            if not ComparisonAnalysis.valid_number(value) or value > 1:
                raise ValueError("Invalid p-value.")  # Reject invalid probabilities

            valid.append((key, value))  # Preserve valid probabilities

        ordered = sorted(valid, key=lambda item: item[1])  # Sort hypotheses by probability

        count = len(p_values)  # Preserve the complete planned hypothesis family

        previous = 0.0  # Initialize the monotonic correction

        for index, (key, value) in enumerate(ordered):  # Apply Holm's step-down procedure

            corrected = min(1.0, (count - index) * value)  # Calculate the adjusted probability

            corrected = max(previous, corrected)  # Enforce monotonic adjusted probabilities

            adjusted[key] = corrected  # Store the corrected result

            previous = corrected  # Preserve the previous correction

        return adjusted  # Return all adjusted probabilities

    @staticmethod
    def validate_pairs(pairs: list[tuple[dict, dict]]) -> None:

        seen = set()  # Track unique matched pair identifiers

        experiments = set()  # Track experiment provenance

        for streaming, non_streaming in pairs:  # Validate each matched pair

            if streaming["inference_mode"] != "streaming":
                raise ValueError("Invalid streaming observation.")  # Verify streaming mode

            if non_streaming["inference_mode"] != "non_streaming":
                raise ValueError("Invalid non-streaming observation.")  # Verify non-streaming mode

            for field in ("experiment_id", "pair_number", "prompt_id", "repetition"):

                if streaming[field] != non_streaming[field]:
                    raise ValueError(f"Pair mismatch: {field}")  # Reject unmatched observations

            if not all(
                record.get("success") is True
                and record.get("eligible_for_comparison") is True
                for record in (streaming, non_streaming)
            ):
                raise ValueError("Ineligible observation.")  # Reject invalid research observations

            pair_number = streaming["pair_number"]  # Retrieve the matched pair identifier

            if pair_number in seen:
                raise ValueError("Duplicate matched pair.")  # Prevent duplicate observations

            seen.add(pair_number)  # Record the validated pair

            experiments.add(streaming["experiment_id"])  # Preserve experiment identity

        if len(experiments) > 1:
            raise ValueError("Mixed experiment identifiers.")  # Prevent cross-experiment mixing

    def analyze_metric(
        self,
        pairs: list[tuple[dict, dict]],
        metric: str,
    ) -> dict:

        baseline = []  # Initialize non-streaming measurements

        comparison = []  # Initialize streaming measurements

        included = []  # Track included matched pairs

        excluded = []  # Track unavailable metric observations

        for streaming, non_streaming in pairs:  # Inspect every matched pair

            stream_value = streaming["metrics"].get(metric)  # Retrieve streaming measurement

            non_stream_value = non_streaming["metrics"].get(metric)  # Retrieve non-streaming measurement

            pair_number = streaming["pair_number"]  # Retrieve the pair identifier

            if not (
                self.valid_number(stream_value)
                and self.valid_number(non_stream_value)
            ):

                excluded.append(pair_number)  # Record unavailable or invalid measurements

                continue  # Exclude both observations from this metric

            baseline.append(float(non_stream_value))  # Store the baseline measurement

            comparison.append(float(stream_value))  # Store the streaming measurement

            included.append(pair_number)  # Record the included matched pair

        result = {
            "metric": metric,
            "pair_count": len(included),
            "included_pair_numbers": included,
            "excluded_pair_numbers": excluded,
            "non_streaming": statistical_analysis.summarize(baseline) if baseline else None,
            "streaming": statistical_analysis.summarize(comparison) if comparison else None,
            "paired_analysis": None,
            "wilcoxon_statistic": None,
            "wilcoxon_p_value": None,
            "holm_adjusted_p_value": None,
            "statistically_significant": None,
        }  # Initialize the structured statistical report

        if len(included) < 2:
            return result  # Avoid unsupported inferential calculations

        paired = statistical_analysis.compare_paired(
            baseline,
            comparison,
        )  # Calculate paired differences and statistical tests

        result["paired_analysis"] = paired  # Preserve comprehensive paired statistics

        differences = paired["paired_differences"]  # Retrieve individual differences

        if any(value != 0 for value in differences):  # Check for nonzero paired differences

            test = stats.wilcoxon(
                differences,
                alternative="two-sided",
                zero_method="wilcox",
                method="auto",
            )  # Execute the two-sided Wilcoxon signed-rank test

            result["wilcoxon_statistic"] = float(test.statistic)  # Preserve the test statistic

            result["wilcoxon_p_value"] = float(test.pvalue)  # Preserve the calculated probability

        return result  # Return the complete metric analysis

    def analyze(
        self,
        pairs: list[tuple[dict, dict]],
        alpha: float = 0.05,
    ) -> dict:

        if not self.valid_number(alpha) or not 0 < alpha < 1:
            raise ValueError("Alpha must be between zero and one.")  # Validate significance threshold

        self.validate_pairs(pairs)  # Validate matched experimental observations

        metrics = {
            metric: self.analyze_metric(pairs, metric)
            for metric in COMPARISON_METRICS
        }  # Calculate all planned statistical comparisons

        p_values = {
            metric: (
                result["paired_analysis"]["paired_t_p_value"]
                if result["paired_analysis"] is not None
                else None
            )
            for metric, result in metrics.items()
        }  # Collect paired t-test probabilities

        adjusted = self.holm_correction(p_values)  # Correct for multiple comparisons

        for metric, result in metrics.items():  # Attach corrected statistical results

            probability = adjusted[metric]  # Retrieve the adjusted probability

            result["holm_adjusted_p_value"] = probability  # Preserve the corrected probability

            result["statistically_significant"] = (
                probability < alpha
                if probability is not None
                else None
            )  # Evaluate corrected statistical significance

        return {
            "experiment_id": pairs[0][0]["experiment_id"] if pairs else None,
            "complete_pair_count": len(pairs),
            "primary_metric": PRIMARY_METRIC,
            "alpha": alpha,
            "difference_direction": "non_streaming_minus_streaming",
            "multiple_testing_method": "Holm",
            "multiple_testing_family_size": len(COMPARISON_METRICS),
            "corrected_test": "two_sided_paired_t_test",
            "analysis_type": "exploratory",
            "metrics": metrics,
        }  # Return the complete research analysis

    @staticmethod
    def print_report(report: dict) -> None:

        print("\n===== ADVANCED COMPARATIVE STATISTICS =====")  # Display the statistical report heading

        print("Experiment ID:", report["experiment_id"])  # Display experiment provenance

        print("Complete pairs:", report["complete_pair_count"])  # Display the matched sample size

        print("Primary metric:", report["primary_metric"])  # Display the primary outcome

        for metric, result in report["metrics"].items():  # Display every evaluated metric

            print(f"\n--- {metric} ---")  # Display the metric heading

            print("Valid pairs:", result["pair_count"])  # Display the available sample size

            paired = result["paired_analysis"]  # Retrieve paired statistical results

            if paired is None:

                print("Insufficient paired observations.")  # Report unavailable inference

                continue  # Continue to the next metric

            print("Non-streaming mean:", paired["baseline"]["mean"])  # Display baseline performance

            print("Streaming mean:", paired["comparison"]["mean"])  # Display streaming performance

            print("Mean difference:", paired["mean_difference"])  # Display the paired mean difference

            print("95% CI:", paired["difference_summary"]["confidence_interval_95"])  # Display estimation uncertainty

            print("Paired t-test p-value:", paired["paired_t_p_value"])  # Display the unadjusted probability

            print("Wilcoxon p-value:", result["wilcoxon_p_value"])  # Display the sensitivity test

            print("Exact sign-test p-value:", paired["exact_sign_test_p_value"])  # Display directional consistency

            print("Cohen's dz:", paired["cohens_dz"])  # Display standardized effect size

            print("Holm-adjusted p-value:", result["holm_adjusted_p_value"])  # Display corrected probability

            print("Significant after correction:", result["statistically_significant"])  # Display corrected significance

        json.dumps(report, allow_nan=False)  # Verify strict JSON serialization compatibility

        print("\n[PASS] Comparative statistical analysis generated.")  # Confirm report generation


comparison_analysis = ComparisonAnalysis()  # Create the reusable comparison analysis engine
