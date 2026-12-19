
"use client"; // Enable interactive research observation selection

import { useState } from "react"; // Import React state management

import {
  ChartNoAxesCombined,
  FlaskConical,
  Database,
  Cpu,
  Info,
} from "lucide-react"; // Import research dashboard icons

import MetricGrid from "./MetricGrid"; // Import the responsive scientific metric grid

import LatencyChart from "./LatencyChart"; // Import the scientific latency chart
import PipelineBreakdown from "./PipelineBreakdown"; // Import pipeline processing distribution

import LatencyTrendChart from "./LatencyTrendChart"; // Import multi-stage latency trends

import ComparisonPanel from "./ComparisonPanel"; // Import interactive observation comparison

import ResearchStatistics from "./ResearchStatistics"; // Import descriptive scientific statistics
import {
  HISTORICAL_TELEMETRY,
} from "@/data/historicalTelemetry"; // Import verified historical research observations

export default function PerformanceDashboard({ selectedObservationId, onObservationChange }: { selectedObservationId?: string; onObservationChange?: (id: string) => void } = {}) { // Support persistent workspace and standalone dashboard
  const dataset = HISTORICAL_TELEMETRY; // Retrieve the historical research dataset

  const [localSelectedId, setLocalSelectedId] = useState(
    dataset.observations[0]?.id ?? "",
  ); // Select the first available research observation

  const selectedId = selectedObservationId ?? localSelectedId; // Prefer the workspace-owned selection
  const setSelectedId = onObservationChange ?? setLocalSelectedId; // Update the appropriate state owner

  const observation = dataset.observations.find(
    (item) => item.id === selectedId,
  ) ?? dataset.observations[0]; // Retrieve the currently selected observation

  if (!observation) {
    return (
      <div className="rounded-xl border border-border bg-surface p-8 text-center text-muted">
        No research observations are available.
      </div>
    ); // Display an empty state instead of generating artificial measurements
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6">
      {/* Render the scientific dashboard heading */}
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-primary/10 p-3 text-primary">
            <ChartNoAxesCombined size={28} />
          </div>

          <div>
            <h1 className="text-xl font-semibold text-foreground sm:text-2xl">
              Research Performance
            </h1>

            <p className="mt-1 text-sm text-muted">
              Speech conversational AI scientific telemetry
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 rounded-full border border-warning/20 bg-warning/10 px-3 py-1.5 text-xs font-medium text-warning">
          <FlaskConical size={14} />
          Historical telemetry
        </div>
      </header>

      {/* Render the experiment metadata and observation selector */}
      <section className="rounded-xl border border-border bg-surface p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 text-primary">
              <Database size={17} />

              <h2 className="text-sm font-semibold">
                Research experiment
              </h2>
            </div>

            <h3 className="mt-3 font-medium text-foreground">
              {dataset.title}
            </h3>

            <p className="mt-1 text-xs leading-relaxed text-muted">
              {dataset.description}
            </p>

            <p className="mt-3 break-all font-mono text-xs text-muted">
              ID: {dataset.experiment_id}
            </p>
          </div>

          <div className="w-full sm:w-52">
            <label
              htmlFor="research-observation"
              className="mb-2 block text-xs font-medium text-muted"
            >
              Select observation
            </label>

            <select
              id="research-observation"
              value={selectedId}
              onChange={(event) => {
                setSelectedId(event.target.value); // Update all dashboard measurements
              }}
              className="w-full rounded-lg border border-border bg-background px-3 py-2.5 text-sm text-foreground outline-none focus:border-primary"
            >
              {dataset.observations.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>

            <p className="mt-2 text-xs text-muted">
              {dataset.observations.length} recorded observations
            </p>
          </div>
        </div>
      </section>

      {/* Render the selected observation's scientific measurements */}
      <MetricGrid observation={observation} />
      {/* Render individual stage latency and processing distribution */}
      <div className="grid min-w-0 grid-cols-1 gap-6 lg:grid-cols-2">
        <LatencyChart observation={observation} />

        <PipelineBreakdown observation={observation} />
      </div>

      {/* Render latency measurements across all recorded conversation turns */}
      <LatencyTrendChart
        observations={dataset.observations}
      />

      {/* Render interactive baseline and comparison analysis */}
      <ComparisonPanel
        observations={dataset.observations}
      />

      {/* Render descriptive statistics for the complete experiment */}
      <ResearchStatistics
        observations={dataset.observations}
      />


      {/* Render the original experimental model configuration */}
      <section className="rounded-xl border border-border bg-surface p-4 sm:p-5">
        <div className="mb-4 flex items-center gap-2">
          <Cpu size={18} className="text-primary" />

          <h2 className="font-semibold text-foreground">
            Experimental model configuration
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-border bg-background p-3">
            <p className="text-xs text-muted">
              Speech recognition
            </p>

            <p className="mt-2 break-all font-mono text-sm text-success">
              {observation.asr_model}
            </p>
          </div>

          <div className="rounded-lg border border-border bg-background p-3">
            <p className="text-xs text-muted">
              Conversational LLM
            </p>

            <p className="mt-2 break-all font-mono text-sm text-info">
              {observation.llm_model}
            </p>
          </div>

          <div className="rounded-lg border border-border bg-background p-3">
            <p className="text-xs text-muted">
              Speech synthesis
            </p>

            <p className="mt-2 break-all font-mono text-sm text-warning">
              {observation.tts_voice}
            </p>
          </div>
        </div>
      </section>

      {/* Document scientific limitations to prevent misleading interpretation */}
      <section className="rounded-xl border border-border bg-surface p-4 sm:p-5">
        <div className="mb-3 flex items-center gap-2">
          <Info size={18} className="text-muted" />

          <h2 className="font-semibold text-foreground">
            Research limitations
          </h2>
        </div>

        <ul className="list-disc space-y-2 pl-5 text-xs leading-relaxed text-muted">
          {dataset.limitations.map((limitation) => (
            <li key={limitation}>{limitation}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
