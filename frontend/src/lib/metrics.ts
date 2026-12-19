
import type {
    SpokenVoiceMetrics,
    ResearchObservation,
    PipelineStage,
    LatencyChartPoint,
    LatencyComparison,
  } from "@/types/metrics"; // Import scientific telemetry structures

  export const PIPELINE_COLORS = {
    ASR: "#4ade80", // Assign green to speech recognition

    LLM: "#60a5fa", // Assign blue to language model processing

    TTS: "#fbbf24", // Assign amber to speech synthesis

    TOTAL: "#22d3ee", // Assign cyan to end-to-end latency
  } as const;

  export function isValidMeasurement(
    value: unknown,
  ): value is number {
    return (
      typeof value === "number" &&
      Number.isFinite(value) &&
      value >= 0
    ); // Accept only finite nonnegative numerical measurements
  }

  export function formatMeasurement(
    value: number | null | undefined,
    decimals = 3,
  ): string {
    if (!isValidMeasurement(value)) {
      return "—"; // Display unavailable or invalid measurements without inventing values
    }

    return value.toFixed(decimals); // Format valid measurements for the research interface
  }

  export function calculateStageTotal(
    metrics: SpokenVoiceMetrics,
  ): number {
    return (
      metrics.asr_seconds +
      metrics.llm_seconds +
      metrics.tts_seconds
    ); // Calculate the combined processing duration of all three pipeline stages
  }

  export function calculatePipelineOverhead(
    metrics: SpokenVoiceMetrics,
  ): number {
    return (
      metrics.end_to_end_seconds -
      calculateStageTotal(metrics)
    ); // Calculate the signed residual between measured total and combined stage durations
  }

  export function calculatePipelineBreakdown(
    metrics: SpokenVoiceMetrics,
  ): PipelineStage[] {
    const total = calculateStageTotal(metrics); // Calculate the denominator for stage percentages

    const stages = [
      {
        name: "ASR",
        seconds: metrics.asr_seconds,
        color: PIPELINE_COLORS.ASR,
      },
      {
        name: "LLM",
        seconds: metrics.llm_seconds,
        color: PIPELINE_COLORS.LLM,
      },
      {
        name: "TTS",
        seconds: metrics.tts_seconds,
        color: PIPELINE_COLORS.TTS,
      },
    ]; // Define the individual processing stages

    return stages.map((stage) => ({
      ...stage, // Preserve the original stage information

      percentage:
        total > 0
          ? (stage.seconds / total) * 100
          : 0, // Calculate the stage contribution without dividing by zero
    }));
  }

  export function createLatencyChartData(
    observations: ResearchObservation[],
  ): LatencyChartPoint[] {
    return observations.map((observation) => ({
      label: observation.label, // Assign the observation label

      ASR: observation.metrics.asr_seconds, // Extract ASR latency

      LLM: observation.metrics.llm_seconds, // Extract LLM latency

      TTS: observation.metrics.tts_seconds, // Extract TTS latency

      total: observation.metrics.end_to_end_seconds, // Preserve the independently measured pipeline total
    }));
  }

  export function calculateLatencyComparison(
    baseline: ResearchObservation,
    comparison: ResearchObservation,
  ): LatencyComparison {
    const baselineSeconds =
      baseline.metrics.end_to_end_seconds; // Retrieve the baseline latency

    const comparisonSeconds =
      comparison.metrics.end_to_end_seconds; // Retrieve the comparison latency

    const difference =
      baselineSeconds - comparisonSeconds; // Calculate the signed latency difference

    return {
      baseline_seconds: baselineSeconds, // Preserve the baseline measurement

      comparison_seconds: comparisonSeconds, // Preserve the comparison measurement

      difference_seconds: difference, // Preserve the absolute difference

      reduction_percentage:
        baselineSeconds > 0
          ? (difference / baselineSeconds) * 100
          : null, // Calculate the relative latency reduction

      speedup_ratio:
        comparisonSeconds > 0
          ? baselineSeconds / comparisonSeconds
          : null, // Calculate the baseline-to-comparison latency ratio
    };
  }

  export function calculateMean(
    values: Array<number | null | undefined>,
  ): number | null {
    const validValues = values.filter(
      isValidMeasurement,
    ); // Exclude unavailable and invalid measurements

    if (validValues.length === 0) {
      return null; // Return unavailable when no valid measurements exist
    }

    const total = validValues.reduce(
      (sum, value) => sum + value,
      0,
    ); // Calculate the sum of valid measurements

    return total / validValues.length; // Calculate the arithmetic mean
  }

  export function validateSpokenVoiceMetrics(
    metrics: SpokenVoiceMetrics,
  ): string[] {
    const errors: string[] = []; // Collect scientific validation errors

    const requiredMeasurements = [
      "asr_seconds",
      "llm_seconds",
      "tts_seconds",
      "end_to_end_seconds",
    ] as const; // Define mandatory pipeline measurements

    for (const field of requiredMeasurements) {
      if (!isValidMeasurement(metrics[field])) {
        errors.push(
          `${field} must be a finite nonnegative number.`,
        ); // Report invalid mandatory measurements
      }
    }

    const optionalMeasurements = [
      "asr_real_time_factor",
      "tts_real_time_factor",
      "response_audio_duration_seconds",
      "llm_tokens_per_second",
    ] as const; // Define measurements that may be unavailable

    for (const field of optionalMeasurements) {
      const value = metrics[field]; // Retrieve the optional measurement

      if (
        value !== null &&
        !isValidMeasurement(value)
      ) {
        errors.push(
          `${field} must be null or a finite nonnegative number.`,
        ); // Reject invalid optional measurements
      }
    }

    if (
      metrics.response_audio_duration_seconds !== null &&
      metrics.response_audio_duration_seconds <= 0
    ) {
      errors.push(
        "Response audio duration must be positive when available.",
      ); // Reject impossible generated audio durations
    }

    return errors; // Return all detected scientific validation errors
  }

  export interface DescriptiveStatistics {
    count: number; // Store the number of valid measurements

    excluded_count: number; // Store the number of unavailable or invalid measurements

    mean: number | null; // Store the arithmetic mean

    median: number | null; // Store the middle value of the ordered measurements

    minimum: number | null; // Store the smallest valid measurement

    maximum: number | null; // Store the largest valid measurement

    range: number | null; // Store the difference between maximum and minimum

    sample_standard_deviation: number | null; // Store the sample standard deviation
  }

  export function calculateDescriptiveStatistics(
    values: Array<number | null | undefined>,
  ): DescriptiveStatistics {
    const validValues = values
      .filter(isValidMeasurement)
      .sort((first, second) => first - second); // Filter and sort a new array of valid measurements

    const count = validValues.length; // Count the valid measurements

    const excludedCount = values.length - count; // Count unavailable and invalid measurements

    if (count === 0) {
      return {
        count: 0,
        excluded_count: excludedCount,
        mean: null,
        median: null,
        minimum: null,
        maximum: null,
        range: null,
        sample_standard_deviation: null,
      }; // Return unavailable statistics when no valid observations exist
    }

    const mean =
      validValues.reduce(
        (sum, value) => sum + value,
        0,
      ) / count; // Calculate the arithmetic mean

    const middleIndex = Math.floor(count / 2); // Locate the middle position

    const median =
      count % 2 === 0
        ? (
            validValues[middleIndex - 1] +
            validValues[middleIndex]
          ) / 2
        : validValues[middleIndex]; // Calculate the median for odd or even sample sizes

    const minimum = validValues[0]; // Retrieve the smallest measurement

    const maximum = validValues[count - 1]; // Retrieve the largest measurement

    const squaredDifferences = validValues.reduce(
      (sum, value) => sum + (value - mean) ** 2,
      0,
    ); // Calculate the sum of squared deviations from the mean

    const sampleStandardDeviation =
      count >= 2
        ? Math.sqrt(
            squaredDifferences / (count - 1),
          )
        : null; // Calculate sample standard deviation using Bessel's correction

    return {
      count, // Preserve the valid sample size

      excluded_count: excludedCount, // Preserve the excluded measurement count

      mean, // Return the arithmetic mean

      median, // Return the median

      minimum, // Return the minimum measurement

      maximum, // Return the maximum measurement

      range: maximum - minimum, // Calculate the observed measurement range

      sample_standard_deviation:
        sampleStandardDeviation, // Return the sample standard deviation
    };
  }
