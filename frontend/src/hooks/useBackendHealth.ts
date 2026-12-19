
"use client"; // Enable client-side React hooks and browser API requests

import { useEffect, useState } from "react"; // Import React state and lifecycle utilities

import { getBackendHealth } from "../lib/api/system"; // Import the existing typed health endpoint

import { isApiError } from "../lib/api/errors"; // Import structured API error identification

import {
  DEFAULT_HEALTH_POLL_INTERVAL_MS,
  DEFAULT_HEALTH_TIMEOUT_MS,
  INITIAL_BACKEND_HEALTH,
} from "../types/health"; // Import default health monitoring configuration

import type {
  BackendHealthOptions,
  BackendHealthSnapshot,
} from "../types/health"; // Import health monitoring type definitions

const MAX_TIMER_DELAY_MS =
  2_147_483_647; // Define the maximum supported JavaScript timer delay

function normalizeDelay(
  value: number | undefined,
  fallback: number,
): number {
  if (
    typeof value !== "number" ||
    !Number.isFinite(value) ||
    value <= 0 ||
    value > MAX_TIMER_DELAY_MS
  ) {
    return fallback; // Use the default when the supplied delay is invalid
  }

  return Math.max(1, Math.floor(value)); // Return a valid positive integer delay
}

export function useBackendHealth(
  options: BackendHealthOptions = {},
): BackendHealthSnapshot {
  const pollIntervalMs = normalizeDelay(
    options.pollIntervalMs,
    DEFAULT_HEALTH_POLL_INTERVAL_MS,
  ); // Resolve the configured health polling interval

  const timeoutMs = normalizeDelay(
    options.timeoutMs,
    DEFAULT_HEALTH_TIMEOUT_MS,
  ); // Resolve the configured health request timeout

  const [health, setHealth] =
    useState<BackendHealthSnapshot>(
      () => ({ ...INITIAL_BACKEND_HEALTH }),
    ); // Initialize the complete backend monitoring state

  useEffect(() => {
    let disposed = false; // Track whether this monitoring lifecycle has ended

    let timerId: ReturnType<typeof setTimeout> | null =
      null; // Store the next scheduled polling timer

    let activeController: AbortController | null =
      null; // Store the cancellation controller for the active request

    async function checkHealth(): Promise<void> {
      if (disposed || activeController !== null) {
        return; // Prevent requests after cleanup and overlapping health checks
      }

      const controller =
        new AbortController(); // Create a cancellation controller for this health request

      activeController =
        controller; // Register the currently active health request

      try {
        const response = await getBackendHealth({
          signal: controller.signal, // Allow lifecycle cleanup to cancel the request
          timeoutMs, // Apply the configured request timeout
        }); // Retrieve and validate the real backend health response

        if (disposed || controller.signal.aborted) {
          return; // Prevent obsolete requests from updating React state
        }

        const checkedAt =
          new Date().toISOString(); // Record the completed health check timestamp

        setHealth({
          status: response.status, // Preserve the validated healthy or degraded state

          response, // Store the validated backend health response

          lastCheckedAt: checkedAt, // Record the latest completed check

          lastSuccessfulAt: checkedAt, // Record the latest valid backend response

          error: null, // Clear any previous communication failure

          consecutiveFailures: 0, // Reset consecutive request failures
        }); // Publish the updated health monitoring snapshot
      } catch (error: unknown) {
        if (disposed || controller.signal.aborted) {
          return; // Ignore requests cancelled during component cleanup
        }

        const errorMessage = isApiError(error)
          ? error.message
          : "Backend health verification failed."; // Normalize the communication error

        const checkedAt =
          new Date().toISOString(); // Record the failed health check timestamp

        setHealth((previousHealth) => ({
          status: "offline", // Indicate that a valid backend response is unavailable

          response: null, // Avoid displaying obsolete connectivity information

          lastCheckedAt: checkedAt, // Record the latest completed request attempt

          lastSuccessfulAt:
            previousHealth.lastSuccessfulAt, // Preserve the last valid response timestamp

          error: errorMessage, // Store the normalized communication failure

          consecutiveFailures:
            previousHealth.consecutiveFailures + 1, // Increment the failure counter
        })); // Publish the failed health monitoring snapshot
      } finally {
        if (activeController === controller) {
          activeController =
            null; // Release the completed request controller
        }

        if (!disposed) {
          timerId = setTimeout(() => {
            timerId = null; // Clear the reference to the completed timer

            void checkHealth(); // Execute the next health verification
          }, pollIntervalMs); // Schedule the next check after the current request completes
        }
      }
    }

    void checkHealth(); // Execute the first health check immediately after mounting

    return () => {
      disposed = true; // Prevent further state updates and polling

      if (timerId !== null) {
        clearTimeout(timerId); // Cancel the scheduled health check

        timerId = null; // Release the polling timer reference
      }

      activeController?.abort(); // Cancel any active health request

      activeController = null; // Release the active request reference
    }; // Clean up monitoring when the component unmounts or configuration changes
  }, [pollIntervalMs, timeoutMs]); // Restart monitoring only when timing configuration changes

  return health; // Expose the latest health monitoring snapshot
}
