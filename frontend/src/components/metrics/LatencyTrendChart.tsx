
"use client"; // Enable interactive latency trend visualization

import {
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts"; // Import multi-series line chart components

import { TrendingUp } from "lucide-react"; // Import the trend analysis icon

import type {
  ResearchObservation,
} from "@/types/metrics"; // Import the scientific observation structure

import {
  createLatencyChartData,
  PIPELINE_COLORS,
  formatMeasurement,
  isValidMeasurement,
} from "@/lib/metrics"; // Import verified chart transformation utilities

interface LatencyTrendChartProps {
  observations: ResearchObservation[]; // Receive the experimental observations
}

export default function LatencyTrendChart({
  observations,
}: LatencyTrendChartProps) {
  const orderedObservations = [...observations].sort(
    (first, second) =>
      first.turn_number - second.turn_number,
  ); // Sort observations without mutating the original dataset

  const chartData = createLatencyChartData(
    orderedObservations,
  ); // Transform research observations into chart-compatible records

  const validData =
    chartData.length > 0 &&
    chartData.every(
      (point) =>
        isValidMeasurement(point.ASR) &&
        isValidMeasurement(point.LLM) &&
        isValidMeasurement(point.TTS) &&
        isValidMeasurement(point.total),
    ); // Require valid scientific latency measurements

  return (
    <section className="min-w-0 rounded-xl border border-border bg-surface p-4 sm:p-5">
      {/* Render the latency trend heading */}
      <div className="mb-2 flex items-center gap-2">
        <TrendingUp
          size={20}
          className="text-primary"
        />

        <h2 className="font-semibold text-foreground">
          Conversation latency trends
        </h2>
      </div>

      <p className="text-xs text-muted">
        Processing duration across recorded conversation turns
      </p>

      {validData ? (
        <>
          {/* Render the multi-series scientific latency chart */}
          <div className="mt-5 h-[320px] w-full min-w-0">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={chartData}
                margin={{
                  top: 10,
                  right: 15,
                  left: 0,
                  bottom: 10,
                }}
              >
                <CartesianGrid
                  stroke="#263449"
                  strokeDasharray="3 3"
                  vertical={false}
                />

                <XAxis
                  dataKey="label"
                  tick={{
                    fill: "#94a3b8",
                    fontSize: 11,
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
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #263449",
                    borderRadius: "10px",
                    color: "#e2e8f0",
                  }}
                  formatter={(value, name) => [
                    `${formatMeasurement(
                      typeof value === "number"
                        ? value
                        : null,
                      4,
                    )} seconds`,
                    name,
                  ]}
                />

                <Legend
                  wrapperStyle={{
                    fontSize: "12px",
                  }}
                />

                {/* Display speech recognition latency */}
                <Line
                  type="linear"
                  dataKey="ASR"
                  name="ASR"
                  stroke={PIPELINE_COLORS.ASR}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                  isAnimationActive={false}
                />

                {/* Display conversational language model latency */}
                <Line
                  type="linear"
                  dataKey="LLM"
                  name="LLM"
                  stroke={PIPELINE_COLORS.LLM}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                  isAnimationActive={false}
                />

                {/* Display speech synthesis stage latency */}
                <Line
                  type="linear"
                  dataKey="TTS"
                  name="TTS"
                  stroke={PIPELINE_COLORS.TTS}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                  isAnimationActive={false}
                />

                {/* Display the independently measured pipeline total */}
                <Line
                  type="linear"
                  dataKey="total"
                  name="End-to-end"
                  stroke={PIPELINE_COLORS.TOTAL}
                  strokeWidth={3}
                  dot={{ r: 5 }}
                  activeDot={{ r: 7 }}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Provide exact scientific measurements in tabular form */}
          <div className="mt-5 overflow-x-auto">
            <table className="w-full whitespace-nowrap text-left text-xs">
              <caption className="sr-only">
                Recorded conversation latency measurements in seconds
              </caption>

              <thead className="border-b border-border text-muted">
                <tr>
                  <th scope="col" className="px-2 py-3">
                    Observation
                  </th>

                  <th scope="col" className="px-2 py-3">
                    ASR (s)
                  </th>

                  <th scope="col" className="px-2 py-3">
                    LLM (s)
                  </th>

                  <th scope="col" className="px-2 py-3">
                    TTS (s)
                  </th>

                  <th scope="col" className="px-2 py-3">
                    Total (s)
                  </th>
                </tr>
              </thead>

              <tbody>
                {chartData.map((point, index) => (
                  <tr
                    key={orderedObservations[index].id}
                    className="border-b border-border"
                  >
                    <th
                      scope="row"
                      className="px-2 py-3 font-normal text-foreground"
                    >
                      {point.label}
                    </th>

                    <td className="px-2 py-3 font-mono text-success">
                      {formatMeasurement(point.ASR, 4)}
                    </td>

                    <td className="px-2 py-3 font-mono text-info">
                      {formatMeasurement(point.LLM, 4)}
                    </td>

                    <td className="px-2 py-3 font-mono text-warning">
                      {formatMeasurement(point.TTS, 4)}
                    </td>

                    <td className="px-2 py-3 font-mono text-primary">
                      {formatMeasurement(point.total, 4)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <div className="flex h-[320px] items-center justify-center text-sm text-muted">
          Valid latency observations are unavailable.
        </div>
      )}

      {/* Explain the descriptive nature of the connected observations */}
      <p className="mt-4 text-xs leading-relaxed text-muted">
        Lines connect recorded observations for visual
        comparison only. Intermediate values are not
        measured, and the chart does not establish a
        long-term performance trend.
      </p>
    </section>
  );
}
