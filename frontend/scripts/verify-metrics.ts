
import assert from "node:assert/strict"; // Import Node.js assertion utilities

import {
  HISTORICAL_TELEMETRY,
} from "../src/data/historicalTelemetry.ts"; // Import the historical research observations

import {
  calculateStageTotal,
  calculatePipelineOverhead,
  calculatePipelineBreakdown,
  calculateLatencyComparison,
  calculateMean,
  createLatencyChartData,
  formatMeasurement,
  isValidMeasurement,
  validateSpokenVoiceMetrics,
} from "../src/lib/metrics.ts"; // Import scientific calculation functions

function approximatelyEqual(
  actual: number,
  expected: number,
  tolerance = 0.000001,
): void {
  assert.ok(
    Math.abs(actual - expected) <= tolerance,
    `Expected ${expected}, received ${actual}`,
  ); // Compare floating-point measurements using a numerical tolerance
}

const observations =
  HISTORICAL_TELEMETRY.observations; // Retrieve the historical observations

assert.equal(
  observations.length,
  2,
); // Verify the expected observation count

const first = observations[0]; // Retrieve the first conversation turn

const second = observations[1]; // Retrieve the follow-up conversation turn

console.log(
  "\nVOXEVAL AI - SCIENTIFIC METRICS VERIFICATION\n",
); // Display the verification heading

for (const observation of observations) {
  const errors = validateSpokenVoiceMetrics(
    observation.metrics,
  ); // Validate the scientific measurement structure

  assert.deepEqual(errors, []); // Require zero validation errors

  console.log(
    `[PASS] ${observation.label}: valid telemetry`,
  ); // Confirm valid historical telemetry
}

approximatelyEqual(
  calculateStageTotal(first.metrics),
  18.4396,
); // Verify the first observation's combined stage duration

approximatelyEqual(
  calculateStageTotal(second.metrics),
  11.09,
); // Verify the second observation's combined stage duration

console.log(
  "[PASS] Combined stage latency calculations",
); // Confirm stage duration calculations

approximatelyEqual(
  calculatePipelineOverhead(first.metrics),
  0.0001,
); // Verify the first observation's signed residual

approximatelyEqual(
  calculatePipelineOverhead(second.metrics),
  0.0002,
); // Verify the second observation's signed residual

console.log(
  "[PASS] Pipeline residual calculations",
); // Confirm residual calculations

const breakdown = calculatePipelineBreakdown(
  first.metrics,
); // Calculate the first observation's processing distribution

assert.equal(
  breakdown.length,
  3,
); // Require three pipeline stages

approximatelyEqual(
  breakdown.reduce(
    (sum, stage) => sum + stage.percentage,
    0,
  ),
  100,
); // Verify that stage percentages sum to 100 percent

console.log(
  "[PASS] Pipeline percentage calculations",
); // Confirm stage contribution calculations

const comparison = calculateLatencyComparison(
  first,
  second,
); // Compare the historical conversation turns

approximatelyEqual(
  comparison.difference_seconds,
  7.3495,
); // Verify the latency difference

assert.ok(
  comparison.reduction_percentage !== null,
); // Require an available latency reduction

assert.ok(
  comparison.speedup_ratio !== null,
); // Require an available speedup ratio

approximatelyEqual(
  comparison.reduction_percentage,
  (7.3495 / 18.4397) * 100,
); // Verify the latency reduction calculation

approximatelyEqual(
  comparison.speedup_ratio,
  18.4397 / 11.0902,
); // Verify the speedup ratio calculation

console.log(
  "[PASS] Historical latency comparison",
); // Confirm comparison calculations

approximatelyEqual(
  calculateMean([18.4397, 11.0902]) ?? -1,
  14.76495,
); // Verify the mean historical latency

assert.equal(
  calculateMean([null, undefined]),
  null,
); // Verify unavailable mean handling

assert.equal(
  calculateMean([0, null, 10]),
  5,
); // Verify that valid zero measurements are retained

console.log(
  "[PASS] Mean and missing-value handling",
); // Confirm arithmetic mean calculations

assert.equal(
  formatMeasurement(null),
  "—",
); // Verify missing-value formatting

assert.equal(
  formatMeasurement(0),
  "0.000",
); // Verify that zero is not treated as unavailable

assert.equal(
  formatMeasurement(3.5902),
  "3.590",
); // Verify numerical formatting

console.log(
  "[PASS] Scientific measurement formatting",
); // Confirm presentation formatting

assert.equal(
  isValidMeasurement(Number.NaN),
  false,
); // Reject NaN measurements

assert.equal(
  isValidMeasurement(Infinity),
  false,
); // Reject infinite measurements

assert.equal(
  isValidMeasurement(-1),
  false,
); // Reject negative measurements

assert.equal(
  isValidMeasurement("12"),
  false,
); // Reject numerical strings

assert.equal(
  isValidMeasurement(0),
  true,
); // Accept valid zero measurements

const invalidMetrics = {
  ...first.metrics,
  asr_seconds: -1,
}; // Construct deliberately invalid telemetry

assert.ok(
  validateSpokenVoiceMetrics(invalidMetrics).length > 0,
); // Verify that invalid telemetry is rejected

console.log(
  "[PASS] Invalid measurement rejection",
); // Confirm scientific validation rules

const zeroMetrics = {
  ...first.metrics,
  asr_seconds: 0,
  llm_seconds: 0,
  tts_seconds: 0,
  end_to_end_seconds: 0,
}; // Construct a zero-duration edge case

const zeroBreakdown =
  calculatePipelineBreakdown(zeroMetrics); // Evaluate zero-duration stage contributions

assert.ok(
  zeroBreakdown.every(
    (stage) => stage.percentage === 0,
  ),
); // Verify safe division-by-zero handling

console.log(
  "[PASS] Zero-duration edge case",
); // Confirm numerical edge-case handling

const chartData =
  createLatencyChartData(observations); // Transform observations into chart-compatible records

assert.equal(
  chartData.length,
  2,
); // Verify the chart observation count

assert.equal(
  chartData[0].total,
  18.4397,
); // Verify preservation of the independently measured total

console.log(
  "[PASS] Chart dataset transformation",
); // Confirm chart data compatibility

console.table(chartData); // Display the historical latency dataset

console.log(
  `Latency difference: ${comparison.difference_seconds.toFixed(4)} seconds`,
); // Display the measured latency difference

console.log(
  `Latency reduction: ${comparison.reduction_percentage.toFixed(2)}%`,
); // Display the relative latency reduction

console.log(
  `Speedup ratio: ${comparison.speedup_ratio.toFixed(4)}x`,
); // Display the calculated latency ratio

console.log(
  "\nALL SCIENTIFIC METRICS CHECKS PASSED",
); // Confirm successful completion of all assertions
