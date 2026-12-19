
import {
    test,
    expect,
  } from "@playwright/test"; // Import browser integration testing utilities

  test.beforeEach(async ({ page }) => {
    await page.goto("/"); // Open a fresh application session

    await page.getByRole("button", {
      name: "Model Configuration",
    }).click(); // Open the scientific configuration workspace
  });

  test("default configuration is displayed correctly", async ({ page }) => {
    await expect(
      page.getByLabel("Recognition language"),
    ).toHaveValue("auto"); // Verify automatic recognition language detection

    await expect(
      page.getByLabel("Enable word-level timestamps"),
    ).toBeChecked(); // Verify that word timestamps are enabled

    await expect(
      page.getByLabel("Temperature", { exact: true }),
    ).toHaveValue("0.3"); // Verify the default sampling temperature

    await expect(
      page.getByLabel("Maximum generated tokens"),
    ).toHaveValue("128"); // Verify the default generated token limit

    await expect(
      page.getByLabel("Speech speed", { exact: true }),
    ).toHaveValue("1"); // Verify the default synthesis speed

    await expect(
      page.getByLabel("Speech volume", { exact: true }),
    ).toHaveValue("1"); // Verify the default synthesis volume
  });

  test("experiment presets update the configuration", async ({ page }) => {
    const presets = [
      { name: "Low latency", temperature: "0.1", tokens: "64" },
      { name: "Reproducibility", temperature: "0", tokens: "128" },
      { name: "Creative", temperature: "0.9", tokens: "256" },
      { name: "Default", temperature: "0.3", tokens: "128" },
    ]; // Define the expected values for every experiment preset

    for (const preset of presets) {
      await page.getByRole("button", {
        name: new RegExp(`^${preset.name}`),
      }).click(); // Apply the selected experiment preset

      await expect(
        page.getByLabel("Temperature", { exact: true }),
      ).toHaveValue(preset.temperature); // Verify the preset temperature

      await expect(
        page.getByLabel("Maximum generated tokens"),
      ).toHaveValue(preset.tokens); // Verify the preset token limit
    }
  });

  test("invalid token limits disable configuration export", async ({ page }) => {
    const tokenInput =
      page.getByLabel("Maximum generated tokens"); // Locate the token configuration input

    const copyButton =
      page.getByRole("button", {
        name: "Copy Configuration",
      }); // Locate the configuration export button

    for (const value of ["0", "-1", "4097", "128.5", ""]) {
      await tokenInput.fill(value); // Enter an invalid token configuration

      await expect(
        copyButton,
      ).toBeDisabled(); // Prevent exporting an invalid experiment configuration
    }

    for (const value of ["1", "4096", "128"]) {
      await tokenInput.fill(value); // Enter a valid token configuration

      await expect(
        copyButton,
      ).toBeEnabled(); // Permit exporting a valid experiment configuration
    }
  });

  test("custom configuration survives workspace navigation", async ({ page }) => {
    await page.getByLabel(
      "Recognition language",
    ).selectOption("hi"); // Select Hindi speech recognition

    await page.getByLabel(
      "Enable word-level timestamps",
    ).uncheck(); // Disable word-level timestamp generation

    await page.getByLabel(
      "Maximum generated tokens",
    ).fill("256"); // Set a custom generated token limit

    await page.getByRole("button", {
      name: "Research Dashboard",
    }).click(); // Open the scientific research dashboard

    await page.getByRole("button", {
      name: "Conversation",
      exact: true,
    }).click(); // Open the conversation workspace

    await page.getByRole("button", {
      name: "Model Configuration",
    }).click(); // Restore the configuration workspace

    await expect(
      page.getByLabel("Recognition language"),
    ).toHaveValue("hi"); // Verify recognition language preservation

    await expect(
      page.getByLabel("Enable word-level timestamps"),
    ).not.toBeChecked(); // Verify timestamp configuration preservation

    await expect(
      page.getByLabel("Maximum generated tokens"),
    ).toHaveValue("256"); // Verify custom token configuration preservation
  });

  test("configuration snapshot contains selected parameters", async ({ page }) => {
    await page.getByRole("button", {
      name: /^Creative/,
    }).click(); // Apply the creative experiment preset

    await page.getByLabel(
      "Recognition language",
    ).selectOption("hi"); // Select a custom recognition language

    const snapshotText = await page.locator(
      "#configuration-workspace pre",
    ).innerText(); // Retrieve the visible JSON configuration snapshot

    const snapshot =
      JSON.parse(snapshotText); // Parse the exported experiment configuration

    expect(snapshot.schema_version).toBe("1.0"); // Verify the configuration schema version

    expect(snapshot.parameters.language).toBe("hi"); // Verify the selected recognition language

    expect(snapshot.parameters.temperature).toBe(0.9); // Verify the selected temperature

    expect(snapshot.parameters.max_tokens).toBe(256); // Verify the selected token limit
  });

  test("reset restores the scientific default configuration", async ({ page }) => {
    await page.getByRole("button", {
      name: /^Creative/,
    }).click(); // Modify the default configuration using a preset

    await page.getByLabel(
      "Recognition language",
    ).selectOption("ur"); // Modify the recognition language

    await page.getByRole("button", {
      name: "Reset Defaults",
    }).click(); // Restore the original scientific configuration

    await expect(
      page.getByLabel("Recognition language"),
    ).toHaveValue("auto"); // Verify recognition language restoration

    await expect(
      page.getByLabel("Temperature", { exact: true }),
    ).toHaveValue("0.3"); // Verify temperature restoration

    await expect(
      page.getByLabel("Maximum generated tokens"),
    ).toHaveValue("128"); // Verify token limit restoration
  });
