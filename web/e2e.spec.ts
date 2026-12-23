import { test, expect } from "@playwright/test";
test("inspect, export, run and review", async ({ page }) => {
  await page.goto("http://127.0.0.1:3100");
  await page.getByLabel("Access token").fill(process.env.TEST_TOKEN!);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Monthly merchandise sales")).toBeVisible();
  const file = page.waitForEvent("download");
  await page.getByText("Export JSON").click();
  expect((await file).suggestedFilename()).toBe("overview.json");
  await page.getByText("Customers", { exact: true }).first().click();
  await expect(page.getByText(/Validation winner/)).toBeVisible();
  await page.getByText("Run analysis").click();
  await expect(page.getByLabel("Run history").locator("option")).toHaveCount(2);
  await expect(page.getByText("Promote")).toBeVisible({ timeout: 30000 });
  page.once("dialog", (dialog) => dialog.accept("Test validation reviewed"));
  await page.getByText("Promote").click();
  await expect(page.getByText("Rollback")).toBeVisible();
  await page
    .getByRole("button", { name: "Sales", exact: true })
    .first()
    .click();
  await page.getByText("Forecast", { exact: true }).last().click();
  await expect(page.getByText(/Stockouts may censor/)).toBeVisible();
});
