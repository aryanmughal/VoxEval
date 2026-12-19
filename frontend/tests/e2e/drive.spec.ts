import { test, expect } from "@playwright/test";

test("reference and edited correction have separate states", async ({page})=>{
  await page.goto("/drive");
  await expect(page.getByText("20 scenarios")).toBeVisible();
  await page.getByRole("button",{name:"Run comparison"}).click();
  await expect(page.getByText("Pass",{exact:true})).toBeVisible();
  await expect(page.getByText("Fail",{exact:true})).toBeVisible();
  const link = page.waitForEvent("download");
  await page.getByRole("button",{name:"JSON"}).click();
  expect((await link).suggestedFilename()).toContain("navigation-1-english");
  await page.getByRole("button",{name:"Copy original"}).click();
  await page.getByRole("button",{name:"Run comparison"}).click();
  await expect(page.getByText("Pass",{exact:true})).toHaveCount(2);
  await page.getByRole("button",{name:"Run history"}).click();
  await page.locator(".dl-entry").first().click();
  await expect(page.getByText("Pass",{exact:true})).toHaveCount(2);
  await page.getByRole("combobox",{name:"Language",exact:true}).selectOption("Hindi");
  await expect(page.getByRole("button",{name:"Piper voice"})).toBeDisabled();
  await expect(page.getByText(/शिवाजीनगर/).first()).toBeVisible();
  await page.getByRole("button",{name:"My audio"}).click();
  await expect(page.getByRole("button",{name:"Run comparison"})).toBeDisabled();
  await page.getByRole("button",{name:"WAV upload"}).click();
  await expect(page.getByLabel("Speech WAV")).toBeVisible();
  expect(await page.evaluate(()=>document.body.scrollWidth<=innerWidth)).toBeTruthy();
});
