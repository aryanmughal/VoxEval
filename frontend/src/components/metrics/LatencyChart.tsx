
"use client"; // Enable browser-based interactive chart rendering

import {
  BarChart,
  Bar,
  Cell,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts"; // Import reusable Recharts visualization components

import type {
  ResearchObservation,
} from "@/types/metrics"; // Import the scientific observation structure

import {
  calculatePipelineBreakdown,
  formatMeasurement,
  isValidMeasurement,
} from "@/lib/metrics"; // Import scientific calculation and validation utilities

interface LatencyChartProps {
  observation: ResearchObservation; // Receive the selected research observation
}

export default function LatencyChart({
  observation,
}: LatencyChartProps) {
  const stages = calculatePipelineBreakdown(
    observation.metrics,
  ); // Calculate the individual pipeline stage measurements

  const validStages = stages.every(
    (stage) => isValidMeasurement(stage.seconds),
  ); // Verify that every chart measurement is scientifically valid

  return (
    <section
      aria-label="Pipeline stage latency chart"
      className="min-w-0 rounded-xl border border-border bg-surface p-4 sm:p-5"
    >
      {/* Render the chart title and selected observation */}
      <div className="mb-5">
        <h2 className="font-semibold text-foreground">
          Pipeline stage latency
        </h2>

        <p className="mt-1 text-xs text-muted">
          {observation.label} · Processing duration in seconds
        </p>
      </div>

      {/* Render the interactive chart only for valid measurements */}
      {validStages ? (
        <>
          <div className="h-[280px] w-full min-w-0">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={stages}
                margin={{
                  top: 15,
                  right: 10,
                  left: 0,
                  bottom: 5,
                }}
              >
                <CartesianGrid
                  stroke="#263449"
                  strokeDasharray="3 3"
                  vertical={false}
                />

                <XAxis
                  dataKey="name"
                  tick={{
                    fill: "#94a3b8",
                    fontSize: 12,
                  }}
                  axisLine={false}
                  tickLine={false}
                />

                <YAxis
                  domain={[0, "auto"]}
                  tick={{
                    fill: "#94a3b8",
                    fontSize: 11,
                  }}
                  tickFormatter={(value) => `${value}s`}
                  axisLine={false}
                  tickLine={false}
                  width={45}
                />

                <Tooltip
                  cursor={{
                    fill: "#ffffff08",
                  }}
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #263449",
                    borderRadius: "10px",
                    color: "#e2e8f0",
                  }}
                  labelStyle={{
                    color: "#e2e8f0",
                  }}
                  itemStyle={{
                    color: "#e2e8f0",
                  }}
                  formatter={(value) => [
                    `${formatMeasurement(
                      typeof value === "number" ? value : null,
                      4,
                    )} seconds`,
                    "Processing latency",
                  ]}
                />

                <Bar
                  dataKey="seconds"
                  radius={[6, 6, 0, 0]}
                  maxBarSize={75}
                  isAnimationActive={false}
                >
                  {/* Assign consistent scientific colors to each pipeline stage */}
                  {stages.map((stage) => (
                    <Cell
                      key={stage.name}
                      fill={stage.color}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Provide exact numerical values independently of the chart */}
          <div className="mt-4 grid grid-cols-3 gap-2">
            {stages.map((stage) => (
              <div
                key={stage.name}
                className="min-w-0 rounded-lg border border-border bg-background p-2 text-center sm:p-3"
              >
                <p
                  className="text-xs font-medium"
                  style={{ color: stage.color }}
                >
                  {stage.name}
                </p>

                <p className="mt-1 break-words font-mono text-xs text-foreground sm:text-sm">
                  {formatMeasurement(stage.seconds, 4)} s
                </p>
              </div>
            ))}
          </div>
        </>
      ) : (
        <div className="flex h-[280px] items-center justify-center text-sm text-muted">
          Valid latency measurements are unavailable.
        </div>
      )}

      {/* Explain the scientific interpretation boundary */}
      <p className="mt-4 text-xs leading-relaxed text-muted">
        Stage durations are displayed separately. Their sum may differ
        slightly from the independently measured end-to-end latency.
      </p>
    </section>
  );
}
