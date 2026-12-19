
import {
    Calculator,
    Clock,
    ArrowDown,
    ArrowUp,
    Activity,
    Database,
    Filter,
  } from "lucide-react"; // Import descriptive statistics icons

  import MetricCard from "./MetricCard"; // Import the reusable scientific measurement card

  import type {
    ResearchObservation,
  } from "@/types/metrics"; // Import the scientific observation structure

  import {
    calculateDescriptiveStatistics,
  } from "@/lib/metrics"; // Import descriptive statistical calculations

  interface ResearchStatisticsProps {
    observations: ResearchObservation[]; // Receive the experimental observations
  }

  export default function ResearchStatistics({
    observations,
  }: ResearchStatisticsProps) {
    const latencyValues = observations.map(
      (observation) =>
        observation.metrics.end_to_end_seconds,
    ); // Extract independently measured end-to-end latencies

    const statistics = calculateDescriptiveStatistics(
      latencyValues,
    ); // Calculate descriptive statistics from valid measurements

    return (
      <section className="min-w-0 rounded-xl border border-border bg-surface p-4 sm:p-5">
        {/* Render the descriptive statistics heading */}
        <div className="mb-2 flex items-center gap-2">
          <Calculator
            size={20}
            className="text-primary"
          />

          <h2 className="font-semibold text-foreground">
            Descriptive research statistics
          </h2>
        </div>

        <p className="text-xs text-muted">
          End-to-end latency summary across recorded observations
        </p>

        {/* Render reusable statistical measurement cards */}
        <div className="mt-5 grid grid-cols-1 gap-3 min-[400px]:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            title="Mean latency"
            value={statistics.mean}
            unit="seconds"
            description="Arithmetic mean of valid end-to-end latency measurements."
            icon={Calculator}
            color="#22d3ee"
            decimals={4}
          />

          <MetricCard
            title="Median latency"
            value={statistics.median}
            unit="seconds"
            description="Middle value of the ordered latency measurements."
            icon={Clock}
            color="#60a5fa"
            decimals={4}
          />

          <MetricCard
            title="Minimum latency"
            value={statistics.minimum}
            unit="seconds"
            description="Smallest recorded valid end-to-end latency."
            icon={ArrowDown}
            color="#4ade80"
            decimals={4}
          />

          <MetricCard
            title="Maximum latency"
            value={statistics.maximum}
            unit="seconds"
            description="Largest recorded valid end-to-end latency."
            icon={ArrowUp}
            color="#fbbf24"
            decimals={4}
          />

          <MetricCard
            title="Latency range"
            value={statistics.range}
            unit="seconds"
            description="Difference between maximum and minimum recorded latency."
            icon={Activity}
            color="#a78bfa"
            decimals={4}
          />

          <MetricCard
            title="Sample standard deviation"
            value={statistics.sample_standard_deviation}
            unit="seconds"
            description="Sample standard deviation using the n-minus-one denominator. At least two valid measurements are required."
            icon={Activity}
            color="#60a5fa"
            decimals={4}
          />

          <MetricCard
            title="Valid observations"
            value={statistics.count}
            unit="observations"
            description="Number of finite nonnegative measurements included in the descriptive statistics."
            icon={Database}
            color="#4ade80"
            decimals={0}
          />

          <MetricCard
            title="Excluded observations"
            value={statistics.excluded_count}
            unit="observations"
            description="Number of unavailable or invalid measurements excluded from the statistical calculations."
            icon={Filter}
            color="#94a3b8"
            decimals={0}
          />
        </div>

        {/* Display the scientific sample-size limitation */}
        {statistics.count < 30 && (
          <div className="mt-5 rounded-lg border border-warning/20 bg-warning/5 p-3">
            <p className="text-xs font-medium text-warning">
              Limited observation count
            </p>

            <p className="mt-1 text-xs leading-relaxed text-muted">
              These statistics describe the available
              observations only. The sample size, experimental
              design and measurement conditions must be
              considered before drawing broader conclusions.
            </p>
          </div>
        )}

        {/* Explain the scope of the statistical calculations */}
        <p className="mt-4 text-xs leading-relaxed text-muted">
          Missing and invalid measurements are excluded
          rather than replaced with zero. No hypothesis
          testing or confidence intervals are calculated
          by this component.
        </p>
      </section>
    );
  }
