
import {
    test,
    expect,
  } from "@playwright/test"; // Import responsive browser testing utilities

  const viewports = [
    { width: 360, height: 640 },
    { width: 390, height: 844 },
    { width: 430, height: 932 },
    { width: 768, height: 1024 },
    { width: 1024, height: 768 },
    { width: 1440, height: 900 },
  ]; // Define the supported viewport verification sizes

  for (const viewport of viewports) {
    test(
      `application fits ${viewport.width}x${viewport.height}`,
      async ({ page }) => {
        await page.setViewportSize(
          viewport,
        ); // Apply the requested viewport dimensions

        await page.goto("/"); // Open the application at the requested viewport size

        await expect(
          page.locator("#conversation-workspace"),
        ).toBeVisible(); // Verify conversation workspace visibility

        const dimensions = await page.evaluate(() => ({
          viewportWidth: window.innerWidth,
          documentWidth: document.documentElement.scrollWidth,
        })); // Measure the browser viewport and document widths

        expect(
          dimensions.documentWidth,
        ).toBeLessThanOrEqual(
          dimensions.viewportWidth + 1,
        ); // Detect unintended page-level horizontal overflow
      },
    );
  }

  test("direct research route loads on a mobile viewport", async ({ page }) => {
    await page.setViewportSize({
      width: 390,
      height: 844,
    }); // Apply a representative mobile viewport

    await page.goto("/research"); // Open the standalone scientific research route

    await expect(
      page.locator("#research-observation"),
    ).toBeVisible(); // Verify that historical observation selection remains accessible

    const dimensions = await page.evaluate(() => ({
      viewportWidth: window.innerWidth,
      documentWidth: document.documentElement.scrollWidth,
    })); // Measure the mobile research page dimensions

    expect(
      dimensions.documentWidth,
    ).toBeLessThanOrEqual(
      dimensions.viewportWidth + 1,
    ); // Verify that the research page does not overflow horizontally
  });

  test("application loads without uncaught browser exceptions", async ({ page }) => {
    const errors: string[] = []; // Collect uncaught browser exceptions

    page.on("pageerror", (error) => {
      errors.push(error.message); // Record browser runtime exceptions
    });

    await page.goto("/"); // Load the conversation workspace

    await page.getByRole("button", {
      name: "Research Dashboard",
    }).click(); // Load the scientific research dashboard

    await expect(
      page.locator("#research-workspace"),
    ).toBeVisible(); // Verify research workspace availability

    await page.getByRole("button", {
      name: "Model Configuration",
    }).click(); // Load the scientific configuration workspace

    await expect(
      page.locator("#configuration-workspace"),
    ).toBeVisible(); // Verify configuration workspace availability

    expect(
      errors,
    ).toEqual([]); // Verify that no uncaught browser exceptions were detected
  });
