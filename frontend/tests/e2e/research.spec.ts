
import {
    test,
    expect,
  } from "@playwright/test"; // Import scientific browser testing utilities

  test.beforeEach(async ({ page }) => {
    await page.goto("/"); // Open a fresh VoxEval AI session

    await page.getByRole("button", {
      name: "Research Dashboard",
    }).click(); // Open the scientific research workspace
  });

  test("historical experiment metadata is displayed", async ({ page }) => {
    const research =
      page.locator("#research-workspace"); // Locate the scientific research workspace

    await expect(
      research.getByText(
        "Complete Spoken Conversation Experiment",
        { exact: true },
      ),
    ).toBeVisible(); // Verify the historical experiment title

    await expect(
      research.getByText(
        /ca4e249a-d54e-472c-b73a-22d7a19c783d/,
      ).first(),
    ).toBeVisible(); // Verify the recorded experiment identifier
  });

  test("historical observations can be selected", async ({ page }) => {
    const selector =
      page.locator("#research-observation"); // Locate the historical observation selector

    await expect(
      selector,
    ).toBeVisible(); // Verify that observation selection is available

    await expect(
      selector.locator("option"),
    ).toHaveCount(2); // Verify the expected number of historical observations

    await selector.selectOption({
      index: 1,
    }); // Select the follow-up observation

    await expect(
      selector,
    ).toHaveValue("historical-turn-002"); // Verify follow-up observation selection
  });

  test("research observation selection survives navigation", async ({ page }) => {
    const selector =
      page.locator("#research-observation"); // Locate the historical observation selector

    await selector.selectOption({
      index: 1,
    }); // Select the follow-up historical observation

    await page.getByRole("button", {
      name: "Model Configuration",
    }).click(); // Navigate to scientific configuration

    await page.getByRole("button", {
      name: "Research Dashboard",
    }).click(); // Restore the research workspace

    await expect(
      selector,
    ).toHaveValue("historical-turn-002"); // Verify preservation of the selected observation
  });

  test("configuration changes preserve historical dashboard content", async ({ page }) => {
    const research =
      page.locator("#research-workspace"); // Locate the scientific research workspace

    await expect(
      page.locator("#research-observation"),
    ).toBeVisible(); // Wait until the research interface is available

    const originalText =
      await research.innerText(); // Capture the visible historical dashboard content

    await page.getByRole("button", {
      name: "Model Configuration",
    }).click(); // Open the scientific configuration workspace

    await page.getByRole("button", {
      name: /^Creative/,
    }).click(); // Apply a different experiment configuration

    await page.getByRole("button", {
      name: "Research Dashboard",
    }).click(); // Restore the historical research dashboard

    const restoredText =
      await research.innerText(); // Capture the restored historical dashboard content

    expect(
      restoredText,
    ).toBe(originalText); // Verify that configuration changes do not alter dashboard content
  });
