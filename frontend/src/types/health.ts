
// VoxEval AI - Backend health monitoring contracts

import type { BackendHealthResponse } from "./api"; // Import the existing validated backend health response

export type BackendConnectionState =
  | "checking" // Initial health verification is pending
  | "healthy" // FastAPI and Ollama are connected
  | "degraded" // FastAPI is reachable but Ollama is unavailable
  | "offline"; // A valid backend health response could not be obtained

export interface BackendHealthSnapshot {
  status: BackendConnectionState; // Store the current connection state

  response: BackendHealthResponse | null; // Store the latest valid health response

  lastCheckedAt: string | null; // Store the latest completed health check timestamp

  lastSuccessfulAt: string | null; // Store the latest valid backend response timestamp

  error: string | null; // Store a normalized communication failure message

  consecutiveFailures: number; // Count consecutive failed health requests
}

export interface BackendHealthOptions {
  pollIntervalMs?: number; // Allow the polling interval to be configured

  timeoutMs?: number; // Allow the request timeout to be configured
}

export const DEFAULT_HEALTH_POLL_INTERVAL_MS =
  15_000; // Wait fifteen seconds between completed health checks

export const DEFAULT_HEALTH_TIMEOUT_MS =
  10_000; // Allow each health request up to ten seconds

export const INITIAL_BACKEND_HEALTH: BackendHealthSnapshot = {
  status: "checking", // Begin in the initial checking state

  response: null, // No validated backend response is available initially

  lastCheckedAt: null, // No health request has completed initially

  lastSuccessfulAt: null, // No valid backend response has been received initially

  error: null, // No communication error has occurred initially

  consecutiveFailures: 0, // Begin with zero consecutive request failures
};
