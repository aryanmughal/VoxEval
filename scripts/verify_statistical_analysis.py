
import json  # Import structured research output formatting

from benchmarks.statistical_analysis import statistical_analysis  # Import the statistical research engine


COLD_TTFT = [
    22.0143,
    7.6734,
    6.0681,
    6.0450,
    8.0451,
]  # Preserve actual cold first-text latency observations


WARM_TTFT = [
    2.6695,
    0.8809,
    0.8499,
    0.6696,
    1.3499,
]  # Preserve actual warm first-text latency observations


COLD_TOTAL_LATENCY = [
    23.2708,
    13.9530,
    12.2863,
    12.1911,
    14.9992,
]  # Preserve actual cold total latency observations


WARM_TOTAL_LATENCY = [
    6.9137,
    4.0881,
    3.9243,
    4.0281,
    6.5587,
]  # Preserve actual warm total latency observations


def main():  # Execute statistical research verification

    print("\n===== VOXEVAL AI STATISTICAL ANALYSIS =====")  # Display the research heading

    print("\n===== FIRST-TEXT LATENCY ANALYSIS =====")  # Display the TTFT analysis heading

    ttft_results = statistical_analysis.compare_paired(
        COLD_TTFT,
        WARM_TTFT,
    )  # Analyze actual paired first-text latency observations

    print(json.dumps(ttft_results, indent=4, allow_nan=False))  # Display complete statistical results

    print("\n===== TOTAL LATENCY ANALYSIS =====")  # Display the total latency heading

    latency_results = statistical_analysis.compare_paired(
        COLD_TOTAL_LATENCY,
        WARM_TOTAL_LATENCY,
    )  # Analyze actual paired total latency observations

    print(json.dumps(latency_results, indent=4, allow_nan=False))  # Display total latency statistics

    print("\n===== RESEARCH SUMMARY =====")  # Display the concise research summary

    print("Experiment pairs:", ttft_results["pair_count"])  # Display the number of paired observations

    print("Cold mean TTFT:", round(ttft_results["baseline"]["mean"], 4))  # Display average cold latency

    print("Warm mean TTFT:", round(ttft_results["comparison"]["mean"], 4))  # Display average warm latency

    print("TTFT reduction (%):", round(ttft_results["percentage_reduction"], 4))  # Display latency reduction

    print("TTFT speedup:", round(ttft_results["latency_ratio"], 4))  # Display the observed latency ratio

    print("Paired t-test p-value:", ttft_results["paired_t_p_value"])  # Display exploratory parametric evidence

    print("Exact sign-test p-value:", ttft_results["exact_sign_test_p_value"])  # Display directional evidence

    print("Cohen's dz:", ttft_results["cohens_dz"])  # Display paired standardized effect size

    print("95% CI of paired differences:", ttft_results["difference_summary"]["confidence_interval_95"])  # Display uncertainty around the mean paired difference

    assert ttft_results["pair_count"] == 5  # Verify the actual experiment size

    assert ttft_results["positive_differences"] == 5  # Verify all five warm requests were faster

    assert abs(ttft_results["percentage_reduction"] - 87.12) < 0.02  # Verify the previously reported latency reduction

    assert abs(ttft_results["exact_sign_test_p_value"] - 0.0625) < 1e-10  # Verify the exact sign-test calculation

    print("\n[PASS] Statistical research analysis verified.")  # Confirm successful statistical verification


if __name__ == "__main__":  # Execute only when invoked directly

    main()  # Start statistical research verification
