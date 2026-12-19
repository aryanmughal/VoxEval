
import math  # Import mathematical validation

import numpy as np  # Import numerical computation
from scipy import stats  # Import statistical analysis functions

from benchmarks.statistical_analysis import statistical_analysis  # Reuse existing descriptive statistics


PRIMARY_METRICS = (
    "ttft_approximation_seconds",
    "prompt_processing_seconds",
    "total_latency_seconds",
)  # Define the primary statistical comparison family


CONTEXT_METRICS = (
    *PRIMARY_METRICS,
    "generation_time_seconds",
    "tokens_per_second",
    "generated_tokens",
)  # Define all exploratory performance metrics


class ContextAnalysis:  # Define the reusable context statistical analysis engine

    @staticmethod
    def valid_number(value):

        return (
            type(value) in (int, float)
            and math.isfinite(value)
            and value >= 0
        )  # Accept only finite nonnegative numerical measurements


    @staticmethod
    def holm_correction(p_values):

        valid = sorted(
            (
                (key, value)
                for key, value in p_values.items()
                if value is not None
            ),
            key=lambda item: item[1],
        )  # Sort available p-values in ascending order

        adjusted = {
            key: None for key in p_values
        }  # Preserve unavailable statistical comparisons

        previous = 0.0  # Initialize the monotonic adjustment

        family_size = len(p_values)  # Preserve the complete planned comparison family

        for index, (key, value) in enumerate(valid):

            corrected = min(
                1.0,
                (family_size - index) * value,
            )  # Apply the Holm correction

            previous = max(
                previous,
                corrected,
            )  # Enforce monotonic adjusted p-values

            adjusted[key] = previous  # Preserve the adjusted significance value

        return adjusted  # Return corrected p-values


    def validate_observations(self, observations, targets, repetitions):

        if not observations:
            raise ValueError("No benchmark observations supplied.")  # Reject empty datasets

        expected = {
            (rep, target)
            for rep in range(1, repetitions + 1)
            for target in targets
        }  # Construct the complete expected repeated-block design

        indexed = {}  # Initialize observation indexing

        experiment_ids = set()  # Track experiment provenance

        for record in observations:

            key = (
                record["repetition"],
                record["target_tokens"],
            )  # Identify the experimental block and context level

            if key not in expected:
                raise ValueError("Unexpected experimental observation.")  # Reject unplanned observations

            if key in indexed:
                raise ValueError("Duplicate experimental observation.")  # Reject duplicated observations

            experiment_ids.add(
                record["experiment_id"]
            )  # Preserve experiment identity

            indexed[key] = record  # Index the research observation

        if set(indexed) != expected:
            raise ValueError("Incomplete experimental design.")  # Reject missing observation records

        if len(experiment_ids) != 1:
            raise ValueError("Mixed experiment identities.")  # Prevent mixing independent experiments

        return indexed  # Return the validated observation index


    def metric_value(self, record, metric):

        if record.get("eligible_for_analysis") is not True:
            return None  # Exclude observations that failed experimental conditions

        if record.get("success") is not True:
            return None  # Exclude unsuccessful inference

        metrics = record.get("metrics") or {}  # Retrieve recorded performance metrics

        value = metrics.get(metric)  # Retrieve the requested metric

        return (
            float(value)
            if self.valid_number(value)
            else None
        )  # Preserve valid measurements without fabricating missing data


    def summarize_groups(self, indexed, targets, repetitions, metric):

        groups = {}  # Initialize grouped descriptive statistics

        for target in targets:

            values = []  # Initialize measurements for the current context level

            for rep in range(1, repetitions + 1):

                value = self.metric_value(
                    indexed[(rep, target)],
                    metric,
                )  # Retrieve an eligible metric measurement

                if value is not None:

                    values.append(value)  # Preserve valid measurements

            groups[str(target)] = {
                "target_tokens": target,
                "valid_observations": len(values),
                "missing_observations": repetitions - len(values),
                "values": values,
                "statistics": (
                    statistical_analysis.summarize(values)
                    if values
                    else None
                ),
            }  # Preserve descriptive statistics and sample coverage

        return groups  # Return statistics for every context level


    def correlation_and_regression(self, indexed, metric):

        x = []  # Initialize measured prompt token counts

        y = []  # Initialize corresponding performance measurements

        for record in indexed.values():

            tokens = record.get(
                "measured_prompt_tokens"
            )  # Retrieve the measured context length

            value = self.metric_value(
                record,
                metric,
            )  # Retrieve the corresponding performance measurement

            if self.valid_number(tokens) and value is not None:

                x.append(float(tokens))  # Preserve the measured context length

                y.append(value)  # Preserve the performance measurement

        result = {
            "sample_count": len(x),
            "pearson_r": None,
            "spearman_rho": None,
            "regression_slope_per_token": None,
            "regression_slope_per_1000_tokens": None,
            "regression_intercept": None,
            "r_squared": None,
            "analysis_type": "pooled_descriptive_exploratory",
        }  # Initialize descriptive association results

        if len(x) < 3:
            return result  # Avoid insufficient-sample calculations

        if len(set(x)) < 2 or len(set(y)) < 2:
            return result  # Avoid undefined constant-input correlations

        pearson = stats.pearsonr(x, y)  # Calculate linear association

        spearman = stats.spearmanr(x, y)  # Calculate rank association

        regression = stats.linregress(x, y)  # Fit a descriptive linear regression

        result.update({
            "pearson_r": float(pearson.statistic),
            "spearman_rho": float(spearman.statistic),
            "regression_slope_per_token": float(regression.slope),
            "regression_slope_per_1000_tokens": float(regression.slope * 1000),
            "regression_intercept": float(regression.intercept),
            "r_squared": float(regression.rvalue ** 2),
        })  # Preserve descriptive association and regression measurements

        return result  # Return exploratory association results


    def friedman_analysis(self, indexed, targets, repetitions, metric):

        complete_blocks = []  # Initialize complete repeated blocks

        matrix = []  # Initialize the repeated-measures matrix

        for rep in range(1, repetitions + 1):

            row = [
                self.metric_value(
                    indexed[(rep, target)],
                    metric,
                )
                for target in targets
            ]  # Retrieve every context measurement within the block

            if all(value is not None for value in row):

                complete_blocks.append(rep)  # Preserve complete block identity

                matrix.append(row)  # Preserve matched measurements

        result = {
            "complete_blocks": complete_blocks,
            "block_count": len(matrix),
            "condition_count": len(targets),
            "statistic": None,
            "p_value": None,
            "kendalls_w": None,
            "holm_adjusted_p_value": None,
            "significant_after_holm": None,
            "p_value_method": "asymptotic_friedman",
        }  # Initialize repeated-block statistical results

        if len(matrix) < 3 or len(targets) < 3:
            return result  # Avoid insufficient repeated-block comparisons

        if all(len(set(row)) == 1 for row in matrix):
            return result  # Avoid undefined statistics when every block is tied

        array = np.asarray(
            matrix,
            dtype=float,
        )  # Convert matched observations into a numerical matrix

        test = stats.friedmanchisquare(
            *array.T
        )  # Compare context levels using repeated-block measurements

        if not math.isfinite(test.statistic) or not math.isfinite(test.pvalue):
            return result  # Avoid preserving undefined statistical results

        kendalls_w = test.statistic / (
            len(matrix) * (len(targets) - 1)
        )  # Calculate repeated-measures effect size

        result.update({
            "statistic": float(test.statistic),
            "p_value": float(test.pvalue),
            "kendalls_w": float(kendalls_w),
        })  # Preserve statistical significance and effect size

        return result  # Return repeated-block comparison results


    def sensitivity_analysis(self, indexed, targets, repetitions, metric):

        results = []  # Initialize leave-one-block-out results

        smallest = min(targets)  # Identify the smallest context level

        largest = max(targets)  # Identify the largest context level

        for excluded in range(1, repetitions + 1):

            small_values = []  # Initialize smaller-context measurements

            large_values = []  # Initialize larger-context measurements

            for rep in range(1, repetitions + 1):

                if rep == excluded:
                    continue  # Exclude exactly one experimental block

                small = self.metric_value(
                    indexed[(rep, smallest)],
                    metric,
                )  # Retrieve the smaller-context measurement

                large = self.metric_value(
                    indexed[(rep, largest)],
                    metric,
                )  # Retrieve the matched larger-context measurement

                if small is not None and large is not None:

                    small_values.append(small)  # Preserve the matched baseline

                    large_values.append(large)  # Preserve the matched comparison

            small_mean = (
                float(np.mean(small_values))
                if small_values
                else None
            )  # Calculate the remaining baseline mean

            large_mean = (
                float(np.mean(large_values))
                if large_values
                else None
            )  # Calculate the remaining comparison mean

            ratio = (
                large_mean / small_mean
                if small_mean is not None
                and small_mean > 0
                and large_mean is not None
                else None
            )  # Calculate the remaining latency ratio

            results.append({
                "excluded_repetition": excluded,
                "matched_pairs": len(small_values),
                "smallest_context_mean": small_mean,
                "largest_context_mean": large_mean,
                "largest_to_smallest_ratio": ratio,
            })  # Preserve the sensitivity result

        return results  # Return all leave-one-block-out comparisons


    def analyze(self, observations, targets, repetitions, alpha=0.05):

        if not 0 < alpha < 1:
            raise ValueError("Invalid significance threshold.")  # Validate the significance threshold

        targets = tuple(targets)  # Normalize context levels

        if len(targets) < 3 or len(set(targets)) != len(targets):
            raise ValueError("Invalid context levels.")  # Validate experimental conditions

        if type(repetitions) is not int or repetitions < 1:
            raise ValueError("Invalid repetition count.")  # Validate experimental block count

        indexed = self.validate_observations(
            observations,
            targets,
            repetitions,
        )  # Validate the complete experimental design

        results = {}  # Initialize statistical metric results

        for metric in CONTEXT_METRICS:

            results[metric] = {
                "groups": self.summarize_groups(
                    indexed, targets, repetitions, metric
                ),
                "association": self.correlation_and_regression(
                    indexed, metric
                ),
                "repeated_block_test": (
                    self.friedman_analysis(
                        indexed, targets, repetitions, metric
                    )
                    if metric in PRIMARY_METRICS
                    else None
                ),
                "sensitivity": self.sensitivity_analysis(
                    indexed, targets, repetitions, metric
                ),
            }  # Calculate descriptive and repeated-block research statistics

        p_values = {
            metric: results[metric]["repeated_block_test"]["p_value"]
            for metric in PRIMARY_METRICS
        }  # Collect the planned primary hypothesis tests

        corrected = self.holm_correction(
            p_values
        )  # Correct for multiple primary comparisons

        for metric, adjusted in corrected.items():

            test = results[metric][
                "repeated_block_test"
            ]  # Retrieve the primary statistical comparison

            test["holm_adjusted_p_value"] = adjusted  # Preserve corrected significance

            test["significant_after_holm"] = (
                adjusted < alpha
                if adjusted is not None
                else None
            )  # Determine exploratory corrected significance

        accuracy = {}  # Initialize fixed-task answer accuracy results

        for target in targets:

            records = [
                indexed[(rep, target)]
                for rep in range(1, repetitions + 1)
            ]  # Retrieve every observation at the current context level

            assessed = [
                record for record in records
                if record.get("success") is True
                and type(record.get("answer_correct")) is bool
            ]  # Identify observations with assessable answers

            correct = sum(
                record["answer_correct"] is True
                for record in assessed
            )  # Count correct answers

            accuracy[str(target)] = {
                "assessed_answers": len(assessed),
                "correct_answers": correct,
                "accuracy_percent": (
                    correct / len(assessed) * 100
                    if assessed
                    else None
                ),
            }  # Preserve accuracy and denominator information

        return {
            "experiment_id": observations[0]["experiment_id"],
            "analysis_type": "exploratory_repeated_block_analysis",
            "observation_count": len(observations),
            "targets": list(targets),
            "repetitions": repetitions,
            "alpha": alpha,
            "primary_metrics": list(PRIMARY_METRICS),
            "multiple_testing_method": "Holm",
            "metrics": results,
            "answer_accuracy": accuracy,
        }  # Return the complete statistical research dataset


context_analysis = ContextAnalysis()  # Create the reusable analysis engine
