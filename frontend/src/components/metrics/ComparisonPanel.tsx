
"use client"; // Enable interactive baseline and comparison selection

import { useId, useState } from "react"; // Import React state and identifier utilities

import { GitCompareArrows } from "lucide-react"; // Import the scientific comparison icon

import type {
  ResearchObservation,
} from "@/types/metrics"; // Import the scientific observation structure

import {
  calculateLatencyComparison,
  isValidMeasurement,
  formatMeasurement,
} from "@/lib/metrics"; // Import verified scientific comparison utilities

interface ComparisonPanelProps {
  observations: ResearchObservation[]; // Receive the available research observations
}

export default function ComparisonPanel({
  observations,
}: ComparisonPanelProps) {
  const baselineSelectId = useId(); // Generate an accessible baseline selector identifier

  const comparisonSelectId = useId(); // Generate an accessible comparison selector identifier

  const [baselineId, setBaselineId] = useState(
    observations[0]?.id ?? "",
  ); // Select the first observation as the initial baseline

  const [comparisonId, setComparisonId] = useState(
    observations[1]?.id ?? "",
  ); // Select the second observation as the initial comparison

  const baseline = observations.find(
    (item) => item.id === baselineId,
  ); // Retrieve the selected baseline observation

  const comparison = observations.find(
    (item) => item.id === comparisonId,
  ); // Retrieve the selected comparison observation

  const sameObservation =
    baselineId === comparisonId; // Detect comparison of an observation with itself

  const result =
    baseline &&
    comparison &&
    !sameObservation &&
    isValidMeasurement(
      baseline.metrics.end_to_end_seconds,
    ) &&
    isValidMeasurement(
      comparison.metrics.end_to_end_seconds,
    )
      ? calculateLatencyComparison(
          baseline,
          comparison,
        )
      : null; // Calculate comparison results only for valid distinct observations

  const reduction = result?.reduction_percentage ?? null; // Retrieve the signed latency reduction

  const comparisonColor =
    reduction === null || reduction === 0
      ? "text-muted"
      : reduction > 0
        ? "text-success"
        : "text-danger"; // Select a meaningful color for the direction of change

  const maximumLatency = result
    ? Math.max(
        result.baseline_seconds,
        result.comparison_seconds,
      )
    : 0; // Calculate a common scale for the comparison bars

  const comparisonRows =
    baseline && comparison && result
      ? [
          {
            name: "ASR",
            baseline: baseline.metrics.asr_seconds,
            comparison: comparison.metrics.asr_seconds,
          },
          {
            name: "LLM",
            baseline: baseline.metrics.llm_seconds,
            comparison: comparison.metrics.llm_seconds,
          },
          {
            name: "TTS",
            baseline: baseline.metrics.tts_seconds,
            comparison: comparison.metrics.tts_seconds,
          },
          {
            name: "End-to-end",
            baseline: baseline.metrics.end_to_end_seconds,
            comparison: comparison.metrics.end_to_end_seconds,
          },
        ]
      : []; // Prepare individual stage comparisons

  return (
    <section className="min-w-0 rounded-xl border border-border bg-surface p-4 sm:p-5">
      {/* Render the scientific comparison heading */}
      <div className="mb-2 flex items-center gap-2">
        <GitCompareArrows
          size={20}
          className="text-primary"
        />

        <h2 className="font-semibold text-foreground">
          Comparative performance analysis
        </h2>
      </div>

      <p className="text-xs text-muted">
        Compare two distinct recorded observations
      </p>

      {observations.length >= 2 ? (
        <>
          {/* Render independent baseline and comparison selectors */}
          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor={baselineSelectId}
                className="mb-2 block text-xs text-muted"
              >
                Baseline observation
              </label>

              <select
                id={baselineSelectId}
                value={baselineId}
                onChange={(event) =>
                  setBaselineId(event.target.value)
                }
                className="w-full rounded-lg border border-border bg-background px-3 py-2.5 text-sm text-foreground"
              >
                {observations.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor={comparisonSelectId}
                className="mb-2 block text-xs text-muted"
              >
                Comparison observation
              </label>

              <select
                id={comparisonSelectId}
                value={comparisonId}
                onChange={(event) =>
                  setComparisonId(event.target.value)
                }
                className="w-full rounded-lg border border-border bg-background px-3 py-2.5 text-sm text-foreground"
              >
                {observations.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {result ? (
            <>
              {/* Display calculated scientific comparison metrics */}
              <div className="mt-5 grid grid-cols-1 gap-3 min-[400px]:grid-cols-2">
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-muted">
                    Latency difference
                  </p>

                  <p className="mt-2 font-mono text-xl font-semibold text-foreground">
                    {result.difference_seconds.toFixed(4)} s
                  </p>
                </div>

                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-muted">
                    Latency reduction
                  </p>

                  <p className={`mt-2 font-mono text-xl font-semibold ${comparisonColor}`}>
                    {reduction === null
                      ? "—"
                      : `${reduction.toFixed(2)}%`}
                  </p>
                </div>

                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-muted">
                    Speedup ratio
                  </p>

                  <p className="mt-2 font-mono text-xl font-semibold text-primary">
                    {result.speedup_ratio === null
                      ? "—"
                      : `${result.speedup_ratio.toFixed(4)}×`}
                  </p>
                </div>

                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-muted">
                    Comparison latency
                  </p>

                  <p className="mt-2 font-mono text-xl font-semibold text-foreground">
                    {formatMeasurement(
                      result.comparison_seconds,
                      4,
                    )} s
                  </p>
                </div>
              </div>

              {/* Render proportional latency comparison bars */}
              <div className="mt-6 space-y-4">
                {[
                  {
                    label: baseline?.label ?? "Baseline",
                    role: "Baseline",
                    seconds: result.baseline_seconds,
                    color: "#64748b",
                  },
                  {
                    label: comparison?.label ?? "Comparison",
                    role: "Comparison",
                    seconds: result.comparison_seconds,
                    color: "#22d3ee",
                  },
                ].map((item) => (
                  <div key={item.role}>
                    <div className="mb-2 flex justify-between gap-2 text-xs">
                      <span className="text-muted">
                        {item.role}: {item.label}
                      </span>

                      <span className="font-mono text-foreground">
                        {formatMeasurement(item.seconds, 4)} s
                      </span>
                    </div>

                    <div className="h-4 overflow-hidden rounded-full bg-background">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width:
                            maximumLatency > 0
                              ? `${(item.seconds / maximumLatency) * 100}%`
                              : "0%",
                          backgroundColor: item.color,
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              {/* Display stage-by-stage comparison measurements */}
              <div className="mt-6 overflow-x-auto">
                <table className="w-full whitespace-nowrap text-left text-xs">
                  <caption className="sr-only">
                    Stage latency comparison in seconds
                  </caption>

                  <thead className="border-b border-border text-muted">
                    <tr>
                      <th scope="col" className="px-2 py-3">
                        Stage
                      </th>

                      <th scope="col" className="px-2 py-3">
                        Baseline (s)
                      </th>

                      <th scope="col" className="px-2 py-3">
                        Comparison (s)
                      </th>

                      <th scope="col" className="px-2 py-3">
                        Reduction
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {comparisonRows.map((row) => {
                      const valid =
                        isValidMeasurement(row.baseline) &&
                        isValidMeasurement(row.comparison); // Validate individual stage measurements

                      const percentage =
                        valid && row.baseline > 0
                          ? (
                              (row.baseline - row.comparison) /
                              row.baseline
                            ) * 100
                          : null; // Calculate signed stage latency reduction

                      return (
                        <tr
                          key={row.name}
                          className="border-b border-border"
                        >
                          <th
                            scope="row"
                            className="px-2 py-3 font-normal text-foreground"
                          >
                            {row.name}
                          </th>

                          <td className="px-2 py-3 font-mono text-muted">
                            {formatMeasurement(row.baseline, 4)}
                          </td>

                          <td className="px-2 py-3 font-mono text-muted">
                            {formatMeasurement(row.comparison, 4)}
                          </td>

                          <td
                            className={`px-2 py-3 font-mono ${
                              percentage === null || percentage === 0
                                ? "text-muted"
                                : percentage > 0
                                  ? "text-success"
                                  : "text-danger"
                            }`}
                          >
                            {percentage === null
                              ? "—"
                              : `${percentage.toFixed(2)}%`}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <div className="mt-5 rounded-lg border border-border bg-background p-4 text-sm text-warning">
              {sameObservation
                ? "Select two different observations."
                : "Valid comparison measurements are unavailable."}
            </div>
          )}
        </>
      ) : (
        <p className="mt-5 text-sm text-muted">
          At least two observations are required for comparison.
        </p>
      )}

      {/* Prevent unsupported scientific interpretations */}
      <p className="mt-5 text-xs leading-relaxed text-muted">
        Positive reduction indicates lower observed latency.
        Negative reduction indicates higher observed latency.
        These descriptive comparisons do not establish
        statistical significance or causation.
      </p>
    </section>
  );
}
