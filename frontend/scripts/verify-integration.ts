
import assert from "node:assert/strict"; // Import strict scientific verification assertions

import {
  HISTORICAL_TELEMETRY,
} from "../src/data/historicalTelemetry.ts"; // Import the recorded historical experiment

import {
  calculateStageTotal,
  calculatePipelineBreakdown,
  calculatePipelineOverhead,
  calculateLatencyComparison,
  calculateDescriptiveStatistics,
  createLatencyChartData,
} from "../src/lib/metrics.ts"; // Import scientific measurement utilities

import {
  DEFAULT_EXPERIMENT_CONFIG,
  EXPERIMENT_PRESETS,
  validateExperimentConfig,
  serializeExperimentConfig,
} from "../src/lib/experimentConfig.ts"; // Import experiment configuration utilities

import type {
  ExperimentConfig,
} from "../src/types/experiment.ts"; // Import experiment configuration definitions

let passed = 0; // Track successfully completed integration verification groups

function verify(
  name: string,
  operation: () => void,
) {
  operation(); // Execute the scientific verification operation

  passed += 1; // Increment the successful verification count

  console.log(`[PASS] ${name}`); // Display the verification result
}

function approximatelyEqual(
  actual: number,
  expected: number,
  tolerance = 0.000001,
) {
  assert.ok(
    Math.abs(actual - expected) <= tolerance,
    `Expected ${expected}, received ${actual}`,
  ); // Compare floating-point values using a numerical tolerance
}

const observations =
  HISTORICAL_TELEMETRY.observations; // Retrieve recorded scientific observations

const first =
  observations[0]; // Retrieve the first spoken conversation turn

const followUp =
  observations[1]; // Retrieve the follow-up spoken conversation turn

const originalDataset =
  JSON.stringify(HISTORICAL_TELEMETRY); // Capture the original historical dataset

console.log(
  "\nVOXEVAL AI - SCIENTIFIC INTEGRATION VERIFICATION\n",
); // Display the integration verification heading

verify("Historical observation count", () => {
  assert.equal(
    observations.length,
    2,
  ); // Verify the expected historical observation count
});

verify("Unique observation identifiers", () => {
  const identifiers = observations.map(
    (observation) => observation.id,
  ); // Collect all observation identifiers

  assert.equal(
    new Set(identifiers).size,
    identifiers.length,
  ); // Ensure that every observation has a unique identifier
});

verify("Historical experiment identity", () => {
  assert.equal(
    HISTORICAL_TELEMETRY.experiment_id,
    "ca4e249a-d54e-472c-b73a-22d7a19c783d",
  ); // Verify the identity of the recorded spoken conversation experiment

  for (const observation of observations) {
    assert.equal(
      observation.experiment_id,
      HISTORICAL_TELEMETRY.experiment_id,
    ); // Ensure that every observation belongs to the correct experiment
  }
});

verify("Historical telemetry provenance", () => {
  assert.equal(
    HISTORICAL_TELEMETRY.source,
    "historical",
  ); // Verify the dataset source classification

  for (const observation of observations) {
    assert.equal(
      observation.source,
      "historical",
    ); // Prevent historical observations from being labeled as live inference
  }
});

verify("Conversation turn ordering", () => {
  assert.equal(first.turn_number, 1); // Verify the first conversation turn number

  assert.equal(followUp.turn_number, 2); // Verify the follow-up conversation turn number

  assert.equal(
    first.conversation_id,
    followUp.conversation_id,
  ); // Verify that both observations belong to the same conversation
});

verify("Pipeline stage and total consistency", () => {
  for (const observation of observations) {
    const stageTotal =
      calculateStageTotal(observation.metrics); // Calculate the combined pipeline stage latency

    const residual =
      calculatePipelineOverhead(observation.metrics); // Calculate the signed pipeline residual

    approximatelyEqual(
      stageTotal + residual,
      observation.metrics.end_to_end_seconds,
    ); // Verify the relationship between stage latency and recorded total latency
  }
});

verify("Pipeline percentage normalization", () => {
  for (const observation of observations) {
    const stages =
      calculatePipelineBreakdown(observation.metrics); // Calculate pipeline stage contributions

    const totalPercentage = stages.reduce(
      (total, stage) => total + stage.percentage,
      0,
    ); // Calculate the sum of pipeline contribution percentages

    approximatelyEqual(
      totalPercentage,
      100,
    ); // Verify normalized pipeline contributions
  }
});

verify("Historical latency comparison consistency", () => {
  const comparison =
    calculateLatencyComparison(first, followUp); // Compare the two historical observations

  approximatelyEqual(
    comparison.difference_seconds,
    7.3495,
  ); // Verify the recorded latency difference

  assert.ok(
    comparison.reduction_percentage !== null,
  ); // Verify that the percentage reduction is available

  approximatelyEqual(
    comparison.reduction_percentage,
    (7.3495 / 18.4397) * 100,
  ); // Verify the calculated latency reduction

  assert.ok(
    comparison.speedup_ratio !== null,
  ); // Verify that the speedup ratio is available

  approximatelyEqual(
    comparison.speedup_ratio,
    18.4397 / 11.0902,
  ); // Verify the calculated speedup ratio
});

verify("Statistical and chart dataset consistency", () => {
  const chartData =
    createLatencyChartData(observations); // Generate the chart-compatible historical dataset

  const statistics =
    calculateDescriptiveStatistics(
      chartData.map((point) => point.total),
    ); // Calculate descriptive statistics from the chart dataset

  assert.equal(
    statistics.count,
    observations.length,
  ); // Verify the statistical observation count

  assert.ok(
    statistics.mean !== null,
  ); // Verify that the historical mean is available

  approximatelyEqual(
    statistics.mean,
    14.76495,
  ); // Verify the historical mean latency

  assert.ok(
    statistics.sample_standard_deviation !== null,
  ); // Verify that the sample standard deviation is available

  approximatelyEqual(
    statistics.sample_standard_deviation,
    5.19688128833053,
  ); // Verify historical latency variability
});

verify("Experiment presets preserve historical measurements", () => {
  for (const preset of EXPERIMENT_PRESETS) {
    assert.equal(
      validateExperimentConfig(preset.config).valid,
      true,
    ); // Validate the selected experiment preset

    serializeExperimentConfig(
      preset.config,
    ); // Generate a configuration snapshot

    assert.equal(
      JSON.stringify(HISTORICAL_TELEMETRY),
      originalDataset,
    ); // Verify that preset serialization does not modify historical observations
  }
});

verify("Custom configuration isolation", () => {
  const custom: ExperimentConfig = {
    ...DEFAULT_EXPERIMENT_CONFIG,
    language: "hi",
    word_timestamps: false,
    temperature: 0.7,
    max_tokens: 256,
    speed: 1.5,
    volume: 0.5,
  }; // Create an independent custom experiment configuration

  const snapshot = JSON.parse(
    serializeExperimentConfig(custom),
  ); // Serialize and restore the custom experiment configuration

  assert.deepEqual(
    snapshot.parameters,
    custom,
  ); // Verify configuration parameter preservation

  assert.equal(
    DEFAULT_EXPERIMENT_CONFIG.temperature,
    0.3,
  ); // Verify that scientific defaults remain unchanged

  assert.equal(
    JSON.stringify(HISTORICAL_TELEMETRY),
    originalDataset,
  ); // Verify that custom configuration does not alter historical telemetry
});

verify("Unavailable measurements remain unavailable", () => {
  for (const observation of observations) {
    assert.equal(
      observation.ttft_approximation_seconds,
      null,
    ); // Preserve unavailable time-to-first-text measurements

    assert.equal(
      observation.metrics.llm_tokens_per_second,
      null,
    ); // Preserve unavailable historical token throughput measurements
  }
});

verify("Final historical dataset integrity", () => {
  assert.equal(
    JSON.stringify(HISTORICAL_TELEMETRY),
    originalDataset,
  ); // Verify that integration testing has not modified the original dataset
});

console.log(
  `\n${passed} INTEGRATION VERIFICATION GROUPS PASSED`,
); // Display the completed integration verification count

console.log(
  "ALL SCIENTIFIC INTEGRATION CHECKS PASSED",
); // Display the final scientific integration result
