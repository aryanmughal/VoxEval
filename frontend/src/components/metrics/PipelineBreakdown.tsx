
"use client"; // Enable interactive browser-based chart rendering

import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
} from "recharts"; // Import donut chart visualization components

import { ChartPie } from "lucide-react"; // Import the pipeline distribution icon

import type {
  ResearchObservation,
} from "@/types/metrics"; // Import the scientific observation structure

import {
  calculatePipelineBreakdown,
  calculateStageTotal,
  calculatePipelineOverhead,
  formatMeasurement,
  isValidMeasurement,
} from "@/lib/metrics"; // Import verified scientific calculation utilities

interface PipelineBreakdownProps {
  observation: ResearchObservation; // Receive the selected research observation
}

export default function PipelineBreakdown({
  observation,
}: PipelineBreakdownProps) {
  const metrics = observation.metrics; // Retrieve the selected pipeline measurements

  const stages = calculatePipelineBreakdown(
    metrics,
  ); // Calculate stage durations and percentage contributions

  const stageTotal = calculateStageTotal(
    metrics,
  ); // Calculate the combined stage processing duration

  const residual = calculatePipelineOverhead(
    metrics,
  ); // Calculate the signed difference between measured total and stage sum

  const valid =
    stages.every((stage) =>
      isValidMeasurement(stage.seconds),
    ) &&
    Number.isFinite(stageTotal) &&
    stageTotal > 0; // Require valid measurements and a positive denominator

  const bottleneck = valid
    ? stages.reduce((largest, stage) =>
        stage.seconds > largest.seconds
          ? stage
          : largest,
      )
    : null; // Identify the largest measured processing stage

  return (
    <section className="min-w-0 rounded-xl border border-border bg-surface p-4 sm:p-5">
      {/* Render the pipeline analysis heading */}
      <div className="mb-4 flex items-center gap-2">
        <ChartPie
          size={20}
          className="text-primary"
        />

        <h2 className="font-semibold text-foreground">
          Pipeline processing distribution
        </h2>
      </div>

      <p className="text-xs text-muted">
        {observation.label} · Combined stage processing time
      </p>

      {valid ? (
        <>
          {/* Render the responsive donut chart */}
          <div className="relative mt-4 h-[260px] min-w-0">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={stages}
                  dataKey="seconds"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius="58%"
                  outerRadius="85%"
                  stroke="none"
                  isAnimationActive={false}
                >
                  {stages.map((stage) => (
                    <Cell
                      key={stage.name}
                      fill={stage.color}
                    />
                  ))}
                </Pie>

                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #263449",
                    borderRadius: "10px",
                    color: "#e2e8f0",
                  }}
                  itemStyle={{
                    color: "#e2e8f0",
                  }}
                  formatter={(value) => [
                    `${formatMeasurement(
                      typeof value === "number"
                        ? value
                        : null,
                      4,
                    )} seconds`,
                    "Processing duration",
                  ]}
                />
              </PieChart>
            </ResponsiveContainer>

            {/* Display the combined stage duration inside the donut */}
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <p className="font-mono text-xl font-semibold text-foreground sm:text-2xl">
                {formatMeasurement(stageTotal)}
              </p>

              <p className="text-xs text-muted">
                Stage seconds
              </p>
            </div>
          </div>

          {/* Display exact stage durations and percentage contributions */}
          <div className="space-y-3">
            {stages.map((stage) => (
              <div key={stage.name}>
                <div className="mb-1 flex items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{
                        backgroundColor: stage.color,
                      }}
                    />

                    <span className="font-medium text-foreground">
                      {stage.name}
                    </span>
                  </div>

                  <span className="font-mono text-muted">
                    {formatMeasurement(stage.seconds, 4)} s
                    {" · "}
                    {stage.percentage.toFixed(2)}%
                  </span>
                </div>

                <div className="h-2 overflow-hidden rounded-full bg-background">
                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${stage.percentage}%`,
                      backgroundColor: stage.color,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Identify the largest measured processing contribution */}
          {bottleneck && (
            <div className="mt-5 rounded-lg border border-border bg-background p-3">
              <p className="text-xs text-muted">
                Largest processing contribution
              </p>

              <p
                className="mt-1 font-medium"
                style={{ color: bottleneck.color }}
              >
                {bottleneck.name}
                {" — "}
                {bottleneck.percentage.toFixed(2)}%
              </p>
            </div>
          )}

          {/* Preserve the signed pipeline residual */}
          <div className="mt-3 flex items-center justify-between gap-2 text-xs">
            <span className="text-muted">
              Pipeline residual
            </span>

            <span className="font-mono text-foreground">
              {Number.isFinite(residual)
                ? residual.toFixed(4)
                : "—"} s
            </span>
          </div>
        </>
      ) : (
        <div className="flex h-[260px] items-center justify-center text-sm text-muted">
          Valid pipeline distribution is unavailable.
        </div>
      )}

      {/* Document the scientific denominator and measurement limitations */}
      <p className="mt-4 text-xs leading-relaxed text-muted">
        Percentages use the combined ASR, LLM and TTS
        stage duration as their denominator. The signed
        residual may reflect rounding or additional
        measured processing operations.
      </p>
    </section>
  );
}
