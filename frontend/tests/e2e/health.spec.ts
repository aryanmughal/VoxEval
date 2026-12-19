
import {
    test,
    expect,
  } from "@playwright/test"; // Import the Playwright test runner and assertions

  import {
    HEALTH_ROUTE,
    createGate,
    expectConnectionState,
    expectOllamaState,
    getStatusBar,
    installHealthMock,
    respondHealthy,
  } from "./helpers/health"; // Import reusable health monitoring test utilities

  test.describe("VoxEval AI backend health monitoring", () => {
    test("01 - Initial checking state is displayed", async ({ page }) => {
      const gate = createGate(); // Create a controlled pending health response

      await page.route(HEALTH_ROUTE, async (route) => {
        await gate.promise; // Keep the initial health request pending

        await respondHealthy(route); // Return a valid response after release
      });

      try {
        await page.goto("/"); // Open the application with a pending health request

        await expectConnectionState(
          page,
          "Checking connection...",
        ); // Verify the initial checking state

        await expectOllamaState(
          page,
          "Ollama unverified",
        ); // Verify that Ollama connectivity is not prematurely claimed
      } finally {
        gate.release(); // Release the pending response even if an assertion fails
      }

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Verify the transition to a healthy backend
    });

    test("02 - Healthy backend response is displayed", async ({ page }) => {
      await installHealthMock(page, "healthy"); // Simulate successful backend connectivity

      await page.goto("/"); // Open the VoxEval AI application

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Verify successful backend connectivity

      await expectOllamaState(
        page,
        "Ollama connected",
      ); // Verify successful Ollama connectivity
    });

    test("03 - Healthy metadata and timestamp are displayed", async ({ page }) => {
      await page.setViewportSize({
        width: 1440,
        height: 900,
      }); // Use a desktop viewport that displays all status bar metadata

      await installHealthMock(page, "healthy"); // Simulate a valid healthy response

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Wait for validated health information

      const statusBar = getStatusBar(page); // Locate the application status bar

      await expect(
        statusBar.getByText("qwen2.5:3b", {
          exact: true,
        }),
      ).toBeVisible(); // Verify the validated default model

      const timestamp = statusBar.getByText(
        /^Last checked:/,
      ); // Locate the latest health check timestamp

      await expect(timestamp).toBeVisible(); // Verify that the timestamp is displayed

      await expect(timestamp).not.toContainText(
        "Not checked yet",
      ); // Verify that the first health request completed

      await expect(
        statusBar.getByText("v0.1.0", {
          exact: true,
        }),
      ).toBeVisible(); // Verify the application version
    });

    test("04 - Valid degraded response is distinguished from offline", async ({ page }) => {
      await installHealthMock(page, "degraded"); // Simulate HTTP 503 with a valid degraded payload

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend degraded",
      ); // Verify that the reachable backend is classified as degraded

      await expectOllamaState(
        page,
        "Ollama unavailable",
      ); // Verify the unavailable inference engine indicator
    });

    test("05 - Invalid JSON produces an offline state", async ({ page }) => {
      await installHealthMock(page, "invalid-json"); // Simulate malformed JSON

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend unavailable",
      ); // Verify safe handling of invalid JSON

      await expectOllamaState(
        page,
        "Ollama unverified",
      ); // Verify that invalid responses do not establish Ollama connectivity
    });

    test("06 - Invalid health response structure is rejected", async ({ page }) => {
      await installHealthMock(page, "invalid-response"); // Simulate an incomplete health payload

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend unavailable",
      ); // Verify runtime response validation

      await expectOllamaState(
        page,
        "Ollama unverified",
      ); // Verify that incomplete responses do not establish connectivity
    });

    test("07 - Inconsistent HTTP and health status is rejected", async ({ page }) => {
      await installHealthMock(
        page,
        "inconsistent-status",
      ); // Simulate HTTP 200 with an invalid degraded status combination

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend unavailable",
      ); // Verify HTTP and payload consistency validation
    });

    test("08 - Network failure produces an offline state", async ({ page }) => {
      await installHealthMock(
        page,
        "network-error",
      ); // Simulate a network transport failure

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend unavailable",
      ); // Verify network failure handling

      await expectOllamaState(
        page,
        "Ollama unverified",
      ); // Verify that unavailable connectivity is represented safely
    });

    test("09 - Proxy failure produces an offline state", async ({ page }) => {
      await installHealthMock(
        page,
        "proxy-error",
      ); // Simulate an HTTP 502 upstream proxy failure

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend unavailable",
      ); // Verify that proxy failures are handled without crashing
    });

    test("10 - Pending health request times out safely", async ({ page }) => {
      const gate = createGate(); // Create a health request that remains pending

      await page.route(HEALTH_ROUTE, async (route) => {
        await gate.promise; // Delay the response beyond the API request timeout

        await route.abort("failed").catch(() => undefined); // Safely release the cancelled browser route
      });

      try {
        await page.goto("/"); // Open the application

        await expectConnectionState(
          page,
          "Checking connection...",
        ); // Verify that the pending request initially displays checking

        await expectConnectionState(
          page,
          "Backend unavailable",
          15_000,
        ); // Allow the configured ten-second timeout to expire

        await expect(
          getStatusBar(page).getByRole("status"),
        ).toHaveAttribute(
          "title",
          /timeout|timed out|time limit|exceeded/i,
        ); // Verify that the failure message identifies a timeout
      } finally {
        gate.release(); // Release the controlled route after the test
      }
    });

    test("11 - Offline backend automatically recovers", async ({ page }) => {
      test.setTimeout(45_000); // Allow time for the real polling interval

      const mock = await installHealthMock(
        page,
        "network-error",
      ); // Begin with an unavailable backend

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend unavailable",
      ); // Verify the initial offline condition

      mock.setMode("healthy"); // Simulate backend service recovery

      await expectConnectionState(
        page,
        "Backend connected",
        25_000,
      ); // Verify automatic recovery without reloading the browser

      await expectOllamaState(
        page,
        "Ollama connected",
      ); // Verify restored Ollama connectivity
    });

    test("12 - Degraded backend automatically recovers", async ({ page }) => {
      test.setTimeout(45_000); // Allow time for the real polling interval

      const mock = await installHealthMock(
        page,
        "degraded",
      ); // Begin with unavailable Ollama connectivity

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend degraded",
      ); // Verify the initial degraded condition

      mock.setMode("healthy"); // Simulate restoration of Ollama connectivity

      await expectConnectionState(
        page,
        "Backend connected",
        25_000,
      ); // Verify automatic recovery through the next polling request

      await expectOllamaState(
        page,
        "Ollama connected",
      ); // Verify the recovered inference engine indicator
    });

    test("13 - Periodic polling does not start requests prematurely", async ({ page }) => {
      test.setTimeout(45_000); // Allow time for a complete polling cycle

      const mock = await installHealthMock(
        page,
        "healthy",
      ); // Install a counted healthy response mock

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Wait for the initial successful health response

      const initialCount =
        mock.getRequestCount(); // Capture the request count after initialization

      await page.waitForTimeout(3_000); // Observe a period shorter than the polling interval

      expect(
        mock.getRequestCount(),
      ).toBe(initialCount); // Verify that no premature polling request occurred

      await expect.poll(
        () => mock.getRequestCount(),
        {
          timeout: 20_000, // Allow the next scheduled polling request
          intervals: [250, 500, 1000], // Periodically inspect the intercepted request count
        },
      ).toBeGreaterThan(initialCount); // Verify that automatic polling continues
    });

    test("14 - Pending request is cancelled when the application is left", async ({ page }) => {
      const gate = createGate(); // Create a pending health response

      const requestStarted = createGate(); // Track when the health request begins

      const requestFailed = page.waitForEvent(
        "requestfailed",
        {
          predicate: (request) =>
            request.url().endsWith("/backend-api/health"), // Observe failure of the pending health request
          timeout: 15_000, // Bound the cancellation verification
        },
      ); // Register the failure listener before opening the application

      await page.route(HEALTH_ROUTE, async (route) => {
        requestStarted.release(); // Signal that the health request has started

        await gate.promise; // Keep the request pending

        await route.abort("failed").catch(() => undefined); // Release the route safely after navigation
      });

      try {
        await page.goto("/"); // Open the application

        await requestStarted.promise; // Wait for the health request to begin

        await expectConnectionState(
          page,
          "Checking connection...",
        ); // Confirm that the request remains pending

        await page.goto("about:blank"); // Leave the application and destroy its browser document

        const failedRequest =
          await requestFailed; // Wait for cancellation of the pending browser request

        expect(
          failedRequest.failure(),
        ).not.toBeNull(); // Verify that the request did not complete successfully
      } finally {
        gate.release(); // Release the controlled response
      }
    });

    test("15 - Workspace navigation preserves health monitoring", async ({ page }) => {
      const mock = await installHealthMock(
        page,
        "healthy",
      ); // Install the counted healthy response mock

      await page.setViewportSize({
        width: 1440,
        height: 900,
      }); // Ensure that the desktop sidebar is visible

      await page.goto("/"); // Open the application

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Verify the initial healthy state

      const initialCount =
        mock.getRequestCount(); // Record the initialized health request count

      const navigation = page.getByRole(
        "navigation",
        {
          name: "Application workspaces",
        },
      ); // Locate the shared workspace navigation

      await navigation.getByRole("button", {
        name: "Research Dashboard",
        exact: true,
      }).click(); // Navigate to the research workspace

      await expect(
        page.locator("#research-workspace"),
      ).toBeVisible(); // Verify that the research workspace is displayed

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Verify that the shared status bar remains healthy

      await navigation.getByRole("button", {
        name: "Model Configuration",
        exact: true,
      }).click(); // Navigate to the configuration workspace

      await expect(
        page.locator("#configuration-workspace"),
      ).toBeVisible(); // Verify that the configuration workspace is displayed

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Verify that monitoring remains active

      await navigation.getByRole("button", {
        name: "Conversation",
        exact: true,
      }).click(); // Return to the conversation workspace

      await expect(
        page.locator("#conversation-workspace"),
      ).toBeVisible(); // Verify that the conversation workspace is displayed

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Verify that the status bar remains healthy

      expect(
        mock.getRequestCount(),
      ).toBe(initialCount); // Verify that rapid workspace navigation did not trigger additional initial health requests
    });

    test("16 - Mobile status bar remains visible and responsive", async ({ page }) => {
      await page.setViewportSize({
        width: 390,
        height: 844,
      }); // Simulate a typical mobile browser viewport

      await installHealthMock(
        page,
        "healthy",
      ); // Simulate successful backend connectivity

      await page.goto("/"); // Open the mobile application layout

      await expectConnectionState(
        page,
        "Backend connected",
      ); // Verify that the primary status indicator remains visible

      await expectOllamaState(
        page,
        "Ollama connected",
      ); // Verify that the inference engine status remains visible

      await expect(
        getStatusBar(page),
      ).toBeVisible(); // Verify that the application status bar is displayed

      const dimensions = await page.evaluate(() => ({
        viewportWidth: window.innerWidth, // Measure the visible browser width
        documentWidth: document.documentElement.scrollWidth, // Measure the complete document width
      })); // Retrieve responsive layout measurements

      expect(
        dimensions.documentWidth,
      ).toBeLessThanOrEqual(
        dimensions.viewportWidth + 1,
      ); // Verify that the status bar does not introduce horizontal page overflow
    });
  });
