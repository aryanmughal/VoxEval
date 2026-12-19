
import type { LucideIcon } from "lucide-react"; // Import the reusable icon type

import MetricTooltip from "./MetricTooltip"; // Import the scientific definition component

import {
  formatMeasurement,
  isValidMeasurement,
} from "@/lib/metrics"; // Import scientific measurement utilities

export interface MetricCardProps {
  title: string; // Store the scientific metric name

  value: number | null | undefined; // Store the measurement or its unavailable state

  unit: string; // Store the measurement unit

  description: string; // Store the scientific metric definition

  icon: LucideIcon; // Store the visual metric icon

  color?: string; // Store the optional metric accent color

  decimals?: number; // Store the required display precision
}

export default function MetricCard({
  title,
  value,
  unit,
  description,
  icon: Icon,
  color = "#22d3ee",
  decimals = 3,
}: MetricCardProps) {
  const accent = `color-mix(in srgb, ${color} var(--metric-saturation), var(--foreground))`;
  const available = isValidMeasurement(value); // Determine whether the measurement is scientifically valid

  const formattedValue = formatMeasurement(
    value,
    decimals,
  ); // Format the measurement without replacing missing values with zero

  return (
    <article className="min-w-0 rounded-xl border border-border bg-surface p-4 transition-colors hover:border-primary/30">
      {/* Render the metric icon and scientific definition */}
      <div className="mb-4 flex items-center justify-between gap-2">
        <div
          className="rounded-lg p-2"
          style={{
            color: accent,
            backgroundColor: `${color}18`,
          }}
        >
          <Icon size={21} aria-hidden="true" />
        </div>

        <MetricTooltip description={description} />
      </div>

      {/* Render the scientific metric name */}
      <h3 className="text-sm font-medium text-muted">
        {title}
      </h3>

      {/* Render the measurement using research-oriented typography */}
      <p
        className="mt-2 break-words font-mono text-2xl font-semibold tabular-nums sm:text-3xl"
        style={{
          color: available ? accent : undefined,
        }}
      >
        {formattedValue}
      </p>

      {/* Distinguish unavailable measurements from measured zero values */}
      <p className="mt-1 text-xs text-muted">
        {available ? unit : "Measurement unavailable"}
      </p>
    </article>
  );
}
