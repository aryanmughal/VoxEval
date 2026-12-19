
import {
    test,
    expect,
  } from "@playwright/test"; // Import browser testing and assertion utilities

  test.beforeEach(async ({ page }) => {
    await page.goto("/"); // Open a fresh application session before each test
  });

  test("application loads successfully", async ({ page }) => {
    await expect(
      page.getByRole("button", {
        name: "New Conversation",
      }),
    ).toBeVisible(); // Verify that the conversation interface is available

    await expect(
      page.getByRole("button", {
        name: "Research Dashboard",
      }),
    ).toBeVisible(); // Verify that research navigation is available

    await expect(
      page.getByRole("button", {
        name: "Model Configuration",
      }),
    ).toBeVisible(); // Verify that configuration navigation is available
  });

  test("all three workspaces can be opened", async ({ page }) => {
    await page.getByRole("button", {
      name: "Research Dashboard",
    }).click(); // Open the research workspace

    await expect(
      page.locator("#research-workspace"),
    ).toBeVisible(); // Verify research workspace visibility

    await expect(
      page.locator("#conversation-workspace"),
    ).toBeHidden(); // Verify that the conversation workspace is hidden

    await page.getByRole("button", {
      name: "Model Configuration",
    }).click(); // Open the configuration workspace

    await expect(
      page.locator("#configuration-workspace"),
    ).toBeVisible(); // Verify configuration workspace visibility

    await expect(
      page.locator("#research-workspace"),
    ).toBeHidden(); // Verify that the research workspace is hidden

    await page.getByRole("button", {
      name: "Conversation",
      exact: true,
    }).click(); // Return to the conversation workspace

    await expect(
      page.locator("#conversation-workspace"),
    ).toBeVisible(); // Verify conversation workspace restoration
  });

  test("conversation draft survives workspace navigation", async ({ page }) => {
    const draft =
      "Explain scientific evaluation of conversational AI."; // Define a recognizable unfinished message

    const composer =
      page.locator("#conversation-workspace textarea"); // Locate the conversation message composer

    await composer.fill(draft); // Enter a message without submitting it

    await page.getByRole("button", {
      name: "Model Configuration",
    }).click(); // Switch to model configuration

    await page.getByRole("button", {
      name: "Research Dashboard",
    }).click(); // Switch to the scientific research workspace

    await page.getByRole("button", {
      name: "Conversation",
      exact: true,
    }).click(); // Return to the conversation workspace

    await expect(
      composer,
    ).toHaveValue(draft); // Verify that the unfinished message remains unchanged
  });


test("submitted conversation survives workspace navigation", async ({ page }) => {
  test.setTimeout(360000); // Allow the CPU model to complete a real inference turn
  const created = page.waitForResponse(response => response.url().includes("/backend-api/api/v1/conversations") && response.request().method() === "POST" && response.status() === 201); // Observe actual conversation creation
  await page.getByRole("button", {
    name: "New Conversation",
  }).click(); // Create an independent persistent conversation
  await created; // Wait for backend confirmation

  const message =
    "Explain machine learning evaluation."; // Define a recognizable test message

  const composer =
    page.locator("#conversation-workspace textarea"); // Locate the conversation message composer

  await expect(composer).toBeEnabled({ timeout: 20000 }); // Wait for conversation initialization
  await composer.fill(message); // Enter the demonstration message

  await composer.press("Enter"); // Submit the demonstration message

  const messageLog = page
    .locator("#conversation-workspace")
    .getByRole("log", {
      name: "Conversation messages",
    }); // Restrict message verification to the actual conversation log

  const submittedMessage = messageLog.getByText(
    message,
    { exact: true },
  ); // Locate the submitted message without matching the conversation heading

  await expect(
    submittedMessage,
  ).toHaveCount(1, { timeout: 310000 }); // Wait for completed inference and persisted history

  await expect(
    submittedMessage,
  ).toBeVisible(); // Verify that the submitted message appears
  await expect(composer).toHaveValue(""); // Require successful turn confirmation before navigating

  await page.getByRole("button", {
    name: "Research Dashboard",
  }).click(); // Navigate away from the conversation

  await expect(
    page.locator("#research-workspace"),
  ).toBeVisible(); // Verify that the research workspace opens successfully

  await page.getByRole("button", {
    name: "Conversation",
    exact: true,
  }).click(); // Restore the conversation workspace

  await expect(
    page.locator("#conversation-workspace"),
  ).toBeVisible(); // Verify that the conversation workspace is restored

  await expect(
    submittedMessage,
  ).toHaveCount(1); // Verify that the original message has not been duplicated

  await expect(
    submittedMessage,
  ).toBeVisible(); // Verify that the submitted conversation is preserved
});
