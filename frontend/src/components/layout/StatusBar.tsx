
"use client"; // Enable client-side backend monitoring

import {
  Circle,
  Monitor,
  Cpu,
  Clock3,
  LoaderCircle,
} from "lucide-react"; // Import status bar interface icons

import { APP_CONFIG } from "../../lib/config"; // Import application configuration

import { useBackendHealth } from "../../hooks/useBackendHealth"; // Import the live backend health monitoring hook

import type {
  BackendConnectionState,
} from "../../types/health"; // Import supported connection state definitions

interface StatusPresentation {
  label: string; // Define the visible backend connection label

  colorClass: string; // Define the connection status text color

  ollamaLabel: string; // Define the visible Ollama connection label
}

const STATUS_PRESENTATION: Record<
  BackendConnectionState,
  StatusPresentation
> = {
  checking: {
    label: "Checking connection...", // Display the initial verification state
    colorClass: "text-info", // Use the application information color
    ollamaLabel: "Ollama unverified", // Avoid claiming unverified connectivity
  },

  healthy: {
    label: "Backend connected", // Display successful backend connectivity
    colorClass: "text-success", // Use the application success color
    ollamaLabel: "Ollama connected", // Display validated Ollama connectivity
  },

  degraded: {
    label: "Backend degraded", // Display partial backend availability
    colorClass: "text-warning", // Use the application warning color
    ollamaLabel: "Ollama unavailable", // Display the unavailable inference engine
  },

  offline: {
    label: "Backend unavailable", // Display an unsuccessful health verification
    colorClass: "text-danger", // Use the application error color
    ollamaLabel: "Ollama unverified", // Avoid presenting stale Ollama information
  },
}; // Define consistent presentation for every supported health state

function formatCheckedTime(
  timestamp: string | null,
): string {
  if (timestamp === null) {
    return "Not checked yet"; // Handle the initial monitoring state
  }

  const date =
    new Date(timestamp); // Convert the stored ISO timestamp into a date

  if (Number.isNaN(date.getTime())) {
    return "Time unavailable"; // Handle an invalid timestamp safely
  }

  return date.toLocaleTimeString(undefined, {
    hour: "2-digit", // Display the local hour
    minute: "2-digit", // Display the local minute
    second: "2-digit", // Display the local second
  }); // Format the timestamp using the user's local time settings
}

export function StatusBar() {
  const health =
    useBackendHealth(); // Retrieve the current live backend health snapshot

  const presentation =
    STATUS_PRESENTATION[health.status]; // Resolve the visual representation of the current state

  const checkedTime =
    formatCheckedTime(health.lastCheckedAt); // Format the latest completed health check time

  const defaultModel =
    health.response?.default_model; // Retrieve the validated backend default model

  const statusDescription =
    health.error ?? presentation.label; // Provide additional failure information when available

  return (
    <footer
      className="vox-footer flex min-h-10 shrink-0 flex-wrap items-center justify-between gap-x-4 gap-y-2 border-t border-border bg-surface px-3 py-2 text-xs text-muted"
      aria-label="Application status bar"
    >
      {/* Display the local research environment identification */}
      <div className="hidden items-center gap-2 lg:flex">
        <Monitor
          size={14}
          aria-hidden="true"
        />

        <span>Local AI workspace</span>
      </div>

      {/* Announce connection state changes to assistive technologies */}
      <div
        role="status"
        aria-live="polite"
        aria-atomic="true"
        className={`flex items-center gap-2 font-medium ${presentation.colorClass}`}
        title={statusDescription}
      >
        {health.status === "checking" ? (
          <LoaderCircle
            size={13}
            className="animate-spin motion-reduce:animate-none"
            aria-hidden="true"
          />
        ) : (
          <Circle
            size={9}
            fill="currentColor"
            aria-hidden="true"
          />
        )}

        <span>{presentation.label}</span>
      </div>

      {/* Display validated inference engine connectivity */}
      <div className="flex items-center gap-2">
        <Cpu
          size={13}
          aria-hidden="true"
        />

        <span>{presentation.ollamaLabel}</span>
      </div>

      {/* Display the default model only when a valid response is available */}
      {defaultModel && (
        <div className="hidden items-center gap-1 font-mono xl:flex">
          <span>Default model:</span>

          <span className="text-foreground">
            {defaultModel}
          </span>
        </div>
      )}

      {/* Display the latest completed health check timestamp */}
      <div
        className="hidden items-center gap-2 md:flex"
        title={health.lastCheckedAt ?? undefined}
      >
        <Clock3
          size={13}
          aria-hidden="true"
        />

        <span>Last checked: {checkedTime}</span>
      </div>

      {/* Display the application version */}
      <span className="hidden font-mono sm:inline">
        v{APP_CONFIG.version}
      </span>
    </footer>
  );
}

export default StatusBar; // Support the existing status bar component import
