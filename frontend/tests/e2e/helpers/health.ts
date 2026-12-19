
import { expect } from "@playwright/test"; // Import Playwright assertion utilities

import type {
  Page,
  Route,
} from "@playwright/test"; // Import browser page and network route types

export const HEALTH_ROUTE =
  "**/backend-api/health"; // Match the frontend health API endpoint

export const HEALTHY_RESPONSE = {
  status: "healthy", // Represent successful backend connectivity
  backend: "running", // Confirm that FastAPI is running
  ollama: "connected", // Confirm Ollama connectivity
  default_model: "qwen2.5:3b", // Represent the configured default model
} as const; // Preserve literal response types

export const DEGRADED_RESPONSE = {
  status: "degraded", // Represent partial backend availability
  backend: "running", // Confirm that FastAPI remains reachable
  ollama: "disconnected", // Simulate unavailable Ollama connectivity
  default_model: "qwen2.5:3b", // Preserve the configured default model
} as const; // Preserve literal response types

export type MockHealthMode =
  | "healthy" // Return a valid healthy response
  | "degraded" // Return a valid degraded response
  | "network-error" // Simulate a failed network request
  | "invalid-json" // Return malformed JSON
  | "invalid-response" // Return an invalid response structure
  | "inconsistent-status" // Return inconsistent HTTP and payload status
  | "proxy-error"; // Simulate an unavailable backend proxy

export interface MockHealthController {
  setMode: (mode: MockHealthMode) => void; // Change the simulated backend condition

  getRequestCount: () => number; // Retrieve the number of intercepted requests
}

export async function respondHealthy(
  route: Route,
): Promise<void> {
  await route.fulfill({
    status: 200, // Return successful HTTP status
    json: HEALTHY_RESPONSE, // Return the valid healthy response
  }); // Complete the intercepted request
}

export async function installHealthMock(
  page: Page,
  initialMode: MockHealthMode = "healthy",
): Promise<MockHealthController> {
  let mode = initialMode; // Store the current simulated backend condition

  let requestCount = 0; // Initialize the intercepted request counter

  await page.route(HEALTH_ROUTE, async (route) => {
    requestCount += 1; // Record every intercepted health request

    switch (mode) {
      case "healthy":
        await respondHealthy(route); // Simulate a healthy backend
        break;

      case "degraded":
        await route.fulfill({
          status: 503, // Return the expected degraded HTTP status
          json: DEGRADED_RESPONSE, // Return a valid degraded payload
        });
        break;

      case "network-error":
        await route.abort("failed"); // Simulate a network transport failure
        break;

      case "invalid-json":
        await route.fulfill({
          status: 200, // Simulate an apparently successful HTTP request
          contentType: "application/json", // Declare a JSON response
          body: "{invalid-json", // Return deliberately malformed JSON
        });
        break;

      case "invalid-response":
        await route.fulfill({
          status: 200, // Return successful HTTP status
          json: {
            status: "healthy", // Provide an incomplete health response
          },
        });
        break;

      case "inconsistent-status":
        await route.fulfill({
          status: 200, // Return HTTP 200 incorrectly
          json: DEGRADED_RESPONSE, // Return a degraded response requiring HTTP 503
        });
        break;

      case "proxy-error":
        await route.fulfill({
          status: 502, // Simulate a failed upstream connection
          contentType: "text/plain", // Return a non-JSON proxy error
          body: "Bad Gateway", // Provide the simulated proxy failure message
        });
        break;
    }
  }); // Intercept every frontend health request

  return {
    setMode: (nextMode) => {
      mode = nextMode; // Update the simulated backend condition
    },

    getRequestCount: () => requestCount, // Expose the intercepted request count
  }; // Return the reusable mock controller
}

export function getStatusBar(page: Page) {
  return page.getByRole("contentinfo", {
    name: "Application status bar", // Identify the shared application footer
  }); // Return the status bar locator
}

export async function expectConnectionState(
  page: Page,
  expectedLabel: string,
  timeout = 10_000,
): Promise<void> {
  const statusBar = getStatusBar(page); // Locate the application status bar

  await expect(
    statusBar.getByRole("status"), // Locate the accessible connection announcement
  ).toHaveText(expectedLabel, {
    timeout, // Allow the expected state transition to complete
  }); // Verify the exact connection state
}

export async function expectOllamaState(
  page: Page,
  expectedLabel: string,
): Promise<void> {
  await expect(
    getStatusBar(page).getByText(expectedLabel, {
      exact: true, // Match only the expected Ollama status
    }),
  ).toBeVisible(); // Verify the visible Ollama connection state
}

export function createGate() {
  let release!: () => void; // Store the function that releases the controlled response

  const promise = new Promise<void>((resolve) => {
    release = resolve; // Capture the promise resolution function
  }); // Create a manually controlled asynchronous operation

  return {
    promise, // Expose the pending asynchronous operation
    release, // Allow the test to complete the controlled operation
  }; // Return the reusable asynchronous gate
}
