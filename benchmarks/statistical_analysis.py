
import math  # Import numerical validation and mathematical operations
import statistics  # Import descriptive statistical calculations

from scipy import stats  # Import scientific statistical methods


class StatisticalAnalysis:  # Define the reusable statistical research engine

    @staticmethod
    def validate_values(values: list[float]) -> list[float]:  # Validate numerical observations

        if not values:  # Detect an empty dataset
            raise ValueError("Dataset cannot be empty.")  # Reject missing observations

        cleaned = []  # Initialize the validated dataset

        for value in values:  # Examine every observation

            if isinstance(value, bool) or not isinstance(value, (int, float)):  # Reject invalid numerical types
                raise ValueError("All observations must be numeric.")  # Report invalid input

            if not math.isfinite(value):  # Reject NaN and infinite values
                raise ValueError("All observations must be finite.")  # Protect statistical calculations

            cleaned.append(float(value))  # Store the validated observation

        return cleaned  # Return the validated dataset


    @staticmethod
    def percentile(values: list[float], percentage: float) -> float:  # Calculate an interpolated percentile

        if not 0 <= percentage <= 100:  # Validate the percentile range
            raise ValueError("Percentile must be between 0 and 100.")  # Reject invalid percentages

        ordered = sorted(StatisticalAnalysis.validate_values(values))  # Sort validated observations

        position = (len(ordered) - 1) * percentage / 100  # Calculate the fractional percentile position

        lower = math.floor(position)  # Identify the lower observation

        upper = math.ceil(position)  # Identify the upper observation

        fraction = position - lower  # Calculate the interpolation fraction

        return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction  # Return the interpolated percentile


    def confidence_interval(
        self,
        values: list[float],
        confidence: float = 0.95,
    ) -> dict | None:  # Calculate a Student t confidence interval for the mean

        data = self.validate_values(values)  # Validate the dataset

        if not 0 < confidence < 1:  # Validate the confidence level
            raise ValueError("Confidence must be between zero and one.")  # Reject invalid confidence levels

        if len(data) < 2:  # Detect insufficient observations
            return None  # A sample confidence interval is unavailable

        mean = statistics.mean(data)  # Calculate the sample mean

        deviation = statistics.stdev(data)  # Calculate sample standard deviation

        standard_error = deviation / math.sqrt(len(data))  # Calculate standard error of the mean

        critical_value = float(stats.t.ppf((1 + confidence) / 2, df=len(data) - 1))  # Calculate the Student t critical value

        margin = critical_value * standard_error  # Calculate the confidence interval margin

        return {
            "confidence_level": confidence,
            "lower": mean - margin,
            "upper": mean + margin,
            "margin_of_error": margin,
            "standard_error": standard_error,
        }  # Return the estimated confidence interval


    def summarize(self, values: list[float]) -> dict:  # Calculate comprehensive descriptive statistics

        data = self.validate_values(values)  # Validate the supplied observations

        count = len(data)  # Calculate the sample size

        mean = statistics.mean(data)  # Calculate arithmetic mean

        median = statistics.median(data)  # Calculate the central observation

        variance = statistics.variance(data) if count >= 2 else None  # Calculate sample variance

        deviation = statistics.stdev(data) if count >= 2 else None  # Calculate sample standard deviation

        coefficient = (
            deviation / mean * 100
            if deviation is not None and mean > 0 and min(data) >= 0
            else None
        )  # Calculate relative variability for nonnegative ratio-scale data

        q1 = self.percentile(data, 25)  # Calculate the first quartile

        q3 = self.percentile(data, 75)  # Calculate the third quartile

        return {
            "count": count,
            "mean": mean,
            "median": median,
            "minimum": min(data),
            "maximum": max(data),
            "range": max(data) - min(data),
            "sample_variance": variance,
            "sample_standard_deviation": deviation,
            "coefficient_of_variation_percent": coefficient,
            "p50": self.percentile(data, 50),
            "p90": self.percentile(data, 90),
            "p95": self.percentile(data, 95),
            "p99": self.percentile(data, 99),
            "q1": q1,
            "q3": q3,
            "interquartile_range": q3 - q1,
            "confidence_interval_95": self.confidence_interval(data),
        }  # Return the complete descriptive research summary


    def compare_paired(
        self,
        baseline: list[float],
        comparison: list[float],
    ) -> dict:  # Analyze matched experimental observations

        first = self.validate_values(baseline)  # Validate baseline measurements

        second = self.validate_values(comparison)  # Validate comparison measurements

        if len(first) != len(second):  # Detect unmatched experimental observations
            raise ValueError("Paired datasets must have equal lengths.")  # Reject invalid pairing

        if len(first) < 2:  # Verify sufficient paired observations
            raise ValueError("At least two pairs are required.")  # Reject insufficient samples

        differences = [a - b for a, b in zip(first, second)]  # Calculate individual paired differences

        mean_difference = statistics.mean(differences)  # Calculate the mean paired difference

        difference_deviation = statistics.stdev(differences)  # Calculate paired difference variability

        baseline_mean = statistics.mean(first)  # Calculate baseline mean

        comparison_mean = statistics.mean(second)  # Calculate comparison mean

        reduction = (
            mean_difference / baseline_mean * 100
            if baseline_mean > 0
            else None
        )  # Calculate percentage reduction

        ratio = (
            baseline_mean / comparison_mean
            if comparison_mean > 0
            else None
        )  # Calculate the baseline-to-comparison ratio

        t_statistic = None  # Initialize the paired t statistic

        t_p_value = None  # Initialize the paired t-test probability

        effect_size = None  # Initialize the paired effect size

        if difference_deviation > 0:  # Verify that paired differences have nonzero variability

            test = stats.ttest_rel(first, second)  # Execute a two-sided paired t-test

            t_statistic = float(test.statistic)  # Preserve the calculated t statistic

            t_p_value = float(test.pvalue)  # Preserve the calculated p-value

            effect_size = mean_difference / difference_deviation  # Calculate Cohen's dz

        positive = sum(value > 0 for value in differences)  # Count positive paired differences

        negative = sum(value < 0 for value in differences)  # Count negative paired differences

        ties = sum(value == 0 for value in differences)  # Count unchanged observations

        nonzero = positive + negative  # Calculate the sign-test sample size

        sign_p_value = (
            float(stats.binomtest(positive, nonzero, p=0.5).pvalue)
            if nonzero > 0
            else None
        )  # Calculate the exact two-sided sign-test p-value

        return {
            "pair_count": len(first),
            "baseline": self.summarize(first),
            "comparison": self.summarize(second),
            "paired_differences": differences,
            "difference_summary": self.summarize(differences),
            "mean_difference": mean_difference,
            "percentage_reduction": reduction,
            "latency_ratio": ratio,
            "paired_t_statistic": t_statistic,
            "paired_t_p_value": t_p_value,
            "cohens_dz": effect_size,
            "positive_differences": positive,
            "negative_differences": negative,
            "ties": ties,
            "exact_sign_test_p_value": sign_p_value,
        }  # Return the complete paired statistical analysis


statistical_analysis = StatisticalAnalysis()  # Create the reusable statistical research engine
