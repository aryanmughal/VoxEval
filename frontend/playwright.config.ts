
import {
    defineConfig,
    devices,
  } from "@playwright/test"; // Import Playwright configuration utilities

  export default defineConfig({
    testDir: "./tests/e2e", // Locate the browser integration test files

    fullyParallel: false, // Avoid parallel execution within test files

    workers: 1, // Limit browser testing to one worker

    retries: 0, // Report test failures without automatic retries

    timeout: 30000, // Allow up to thirty seconds for each test

    expect: {
      timeout: 10000, // Allow up to ten seconds for browser assertions
    },

    reporter: [
      ["list"], // Display individual test results in the terminal

      ["html", { open: "never" }], // Generate a browser-readable test report
    ],

    use: {
      baseURL: "http://127.0.0.1:3100", // Use a dedicated frontend testing port

      headless: true, // Run browser tests without displaying a browser window

      screenshot: "only-on-failure", // Capture screenshots when tests fail

      trace: "retain-on-failure", // Preserve diagnostic traces for failed tests

      video: "off", // Avoid unnecessary video recording
    },

    projects: [
      {
        name: "chromium", // Identify the Chromium browser testing project

        use: {
          ...devices["Desktop Chrome"], // Apply standard desktop browser settings
        },
      },
    ],

    webServer: {
      command:
        "node node_modules/next/dist/bin/next dev --hostname 127.0.0.1 --port 3100", // Start an isolated frontend testing server

      url: "http://127.0.0.1:3100", // Wait until the testing server becomes available

      reuseExistingServer: false, // Prevent accidental testing against an unrelated server

      timeout: 120000, // Allow sufficient time for frontend startup
    },
  });
