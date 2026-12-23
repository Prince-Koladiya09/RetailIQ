import { test, expect } from "@playwright/test";
test("browse the five prepared datasets", async ({ page }) => {
  test.skip(!process.env.TEST_CATALOG, "Requires populated local catalog");
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));
  await page.goto("http://127.0.0.1:3210");
  await page.getByLabel("Access token").fill(process.env.TEST_TOKEN!);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("button", { name: "Data explorer" }).click();
  await expect(
    page.getByLabel("Dataset", { exact: true }).locator("option"),
  ).toHaveCount(7);
  await expect(page.getByText("Seed", { exact: true })).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Import dataset" }),
  ).toBeEnabled();
  const picker = page.getByLabel("Dataset", { exact: true });
  await picker.selectOption("m5");
  await picker.selectOption("olist");
  const history = page.getByLabel("Run history").locator("option");
  const before = await history.count();
  await page.getByRole("button", { name: "Import dataset" }).click();
  await expect(history).toHaveCount(before + 1, { timeout: 30000 });
  await expect(history.first()).toContainText("succeeded");
  for (const name of [
    "M5 Walmart",
    "Instacart",
    "IEEE-CIS Fraud",
    "Online Retail II",
    "Olist Brazil",
  ]) {
    const snapshot = page.getByLabel("Snapshot");
    const value = await snapshot
      .locator("option")
      .filter({ hasText: name })
      .first()
      .getAttribute("value");
    await snapshot.selectOption(value!);
    await page
      .getByRole("button", { name: "Executive overview", exact: true })
      .click();
    await expect(page.getByText("Results & methods")).toBeVisible();
    await page.locator("summary").first().click();
    await page.getByRole("button", { name: "Data explorer" }).click();
    await page.getByRole("button", { name: "Features", exact: true }).click();
    await expect(page.getByText("Results & methods")).toBeVisible();
  }
  expect(errors).toEqual([]);
});

test("inspect the ten live workspaces", async ({ page }) => {
  test.skip(!process.env.TEST_CATALOG, "Requires loaded reports");
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:3210");
  await page.getByLabel("Access token").fill(process.env.TEST_TOKEN!);
  await page.getByRole("button", { name: "Sign in" }).click();
  const check = async (section: string, heading: string, tab?: string) => {
    await page
      .locator("nav")
      .getByRole("button", { name: section, exact: true })
      .click();
    if (tab)
      await page
        .locator(".tabs")
        .getByRole("button", { name: tab, exact: true })
        .click();
    await expect(
      page.getByRole("heading", { name: heading, exact: true }).first(),
    ).toBeVisible({ timeout: 10000 });
    expect(errors).toEqual([]);
  };
  await check("Executive overview", "Monthly merchandise sales");
  await page.getByRole("button", { name: "6M" }).click();
  await page.getByLabel("Trend metric").selectOption("Orders");
  await check("Data explorer", "Empirical distribution", "Profile");
  await check("Customer intelligence", "Permutation importance");
  await check("Customer intelligence", "K-means · 90-day behavior", "Segments");
  await check("Forecasting center", "Actual and forecast units");
  await check("Recommendations", "Product picks");
  await check("Fraud monitoring", "Highest ranked transactions");
  await check("Fraud monitoring", "Investigation queue", "Anomalies");
  await check("Product intelligence", "Predicted sentiment");
  await check("Product intelligence", "Frequently paired products", "Baskets");
  await check("Experimentation", "Estimated effects against control");
  await check("Model comparison", "Hyperparameter search");
  await check("Model comparison", "Neural model evaluations", "Neural");
  await check("MLOps", "Model health");
  await check("MLOps", "Input drift", "Drift");
  await page.setViewportSize({ width: 390, height: 860 });
  await check("Executive overview", "Monthly merchandise sales");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
