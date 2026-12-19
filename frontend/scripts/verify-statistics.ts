
import assert from "node:assert/strict"; // Import Node.js assertion utilities

import {
  HISTORICAL_TELEMETRY,
} from "../src/data/historicalTelemetry.ts"; // Import the verified historical research dataset

import {
  calculateDescriptiveStatistics,
  calculateLatencyComparison,
  calculatePipelineBreakdown,
} from "../src/lib/metrics.ts"; // Import scientific statistical and comparison functions

function approximatelyEqual(
  actual: number | null,
  expected: number,
  tolerance = 0.000001,
): void {
  assert.notEqual(actual, null); // Require an available numerical measurement

  assert.ok(
    Math.abs((actual as number) - expected) <= tolerance,
    `Expected ${expected}, received ${actual}`,
  ); // Compare floating-point values using a numerical tolerance
}

console.log(
  "\nVOXEVAL AI - SCIENTIFIC STATISTICS VERIFICATION\n",
); // Display the scientific verification heading

const observations =
  HISTORICAL_TELEMETRY.observations; // Retrieve the historical observations

const latencies = observations.map(
  (observation) =>
    observation.metrics.end_to_end_seconds,
); // Extract measured end-to-end latencies

const statistics =
  calculateDescriptiveStatistics(latencies); // Calculate historical descriptive statistics

assert.equal(
  statistics.count,
  2,
); // Verify the valid observation count

assert.equal(
  statistics.excluded_count,
  0,
); // Verify the excluded observation count

approximatelyEqual(
  statistics.mean,
  14.76495,
); // Verify the arithmetic mean

approximatelyEqual(
  statistics.median,
  14.76495,
); // Verify the median

approximatelyEqual(
  statistics.minimum,
  11.0902,
); // Verify the minimum latency

approximatelyEqual(
  statistics.maximum,
  18.4397,
); // Verify the maximum latency

approximatelyEqual(
  statistics.range,
  7.3495,
); // Verify the observed latency range

approximatelyEqual(
  statistics.sample_standard_deviation,
  7.3495 / Math.sqrt(2),
); // Verify the sample standard deviation for two observations

console.log(
  "[PASS] Historical descriptive statistics",
); // Confirm historical statistical calculations

const oddSample =
  calculateDescriptiveStatistics([5, 1, 3]); // Construct an unordered odd-sized sample

approximatelyEqual(
  oddSample.median,
  3,
); // Verify odd-sized median calculation

console.log(
  "[PASS] Odd-sized median calculation",
); // Confirm odd-sized sample handling

const evenSample =
  calculateDescriptiveStatistics([4, 1, 3, 2]); // Construct an unordered even-sized sample

approximatelyEqual(
  evenSample.median,
  2.5,
); // Verify even-sized median calculation

console.log(
  "[PASS] Even-sized median calculation",
); // Confirm even-sized sample handling

const singleSample =
  calculateDescriptiveStatistics([5]); // Construct a single-observation sample

assert.equal(
  singleSample.sample_standard_deviation,
  null,
); // Reject undefined single-observation sample standard deviation

approximatelyEqual(
  singleSample.range,
  0,
); // Verify that a single observation has zero range

console.log(
  "[PASS] Single-observation handling",
); // Confirm single-observation behavior

const emptySample =
  calculateDescriptiveStatistics([]); // Construct an empty scientific dataset

assert.equal(emptySample.count, 0); // Verify zero valid observations

assert.equal(emptySample.mean, null); // Verify unavailable mean

assert.equal(emptySample.median, null); // Verify unavailable median

assert.equal(emptySample.minimum, null); // Verify unavailable minimum

assert.equal(emptySample.maximum, null); // Verify unavailable maximum

assert.equal(emptySample.range, null); // Verify unavailable range

assert.equal(
  emptySample.sample_standard_deviation,
  null,
); // Verify unavailable sample standard deviation

console.log(
  "[PASS] Empty dataset handling",
); // Confirm empty scientific dataset behavior

const mixedSample =
  calculateDescriptiveStatistics([
    null,
    undefined,
    Number.NaN,
    Infinity,
    -5,
    0,
    10,
  ]); // Construct a dataset containing valid and invalid measurements

assert.equal(
  mixedSample.count,
  2,
); // Verify the valid measurement count

assert.equal(
  mixedSample.excluded_count,
  5,
); // Verify the excluded measurement count

approximatelyEqual(
  mixedSample.mean,
  5,
); // Verify that valid zero measurements remain included

console.log(
  "[PASS] Missing and invalid measurement handling",
); // Confirm scientific missing-value handling

const constantSample =
  calculateDescriptiveStatistics([4, 4, 4]); // Construct a constant measurement dataset

approximatelyEqual(
  constantSample.sample_standard_deviation,
  0,
); // Verify zero variability for identical measurements

console.log(
  "[PASS] Constant dataset variability",
); // Confirm zero standard deviation behavior

const originalValues = [5, 1, 3]; // Construct an unordered source array

calculateDescriptiveStatistics(
  originalValues,
); // Calculate statistics without modifying the source

assert.deepEqual(
  originalValues,
  [5, 1, 3],
); // Verify that the original measurement array remains unchanged

console.log(
  "[PASS] Original dataset immutability",
); // Confirm non-mutating scientific calculations

const forward = calculateLatencyComparison(
  observations[0],
  observations[1],
); // Calculate the original observation comparison

const reverse = calculateLatencyComparison(
  observations[1],
  observations[0],
); // Reverse the comparison direction

approximatelyEqual(
  forward.difference_seconds,
  7.3495,
); // Verify the original signed difference

approximatelyEqual(
  reverse.difference_seconds,
  -7.3495,
); // Verify the reversed signed difference

assert.ok(
  forward.reduction_percentage !== null &&
  forward.reduction_percentage > 0,
); // Verify positive reduction for lower comparison latency

assert.ok(
  reverse.reduction_percentage !== null &&
  reverse.reduction_percentage < 0,
); // Verify negative reduction for higher comparison latency

approximatelyEqual(
  (forward.speedup_ratio ?? 0) *
  (reverse.speedup_ratio ?? 0),
  1,
); // Verify reciprocal speedup ratios

console.log(
  "[PASS] Forward and reverse latency comparison",
); // Confirm directional comparison calculations

for (const observation of observations) {
  const stages = calculatePipelineBreakdown(
    observation.metrics,
  ); // Calculate pipeline contribution percentages

  approximatelyEqual(
    stages.reduce(
      (sum, stage) => sum + stage.percentage,
      0,
    ),
    100,
  ); // Verify that stage contributions sum to 100 percent
}

console.log(
  "[PASS] Pipeline contribution normalization",
); // Confirm percentage normalization

console.table(statistics); // Display the verified historical statistics

console.log(
  "\nALL SCIENTIFIC STATISTICS CHECKS PASSED",
); // Confirm successful scientific verification
