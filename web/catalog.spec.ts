import { test, expect } from "@playwright/test";
test("browse the five prepared datasets", async ({ page }) => {
  test.skip(!process.env.TEST_CATALOG, "Requires populated local catalog");
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));
  await page.goto("http://127.0.0.1:3210");
  await page.getByLabel("Access token").fill(process.env.TEST_TOKEN!);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("button", { name: "Data hub" }).click();
  await expect(
    page.getByLabel("Dataset", { exact: true }).locator("option"),
  ).toHaveCount(5);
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
    await page.getByRole("button", { name: "Overview", exact: true }).click();
    await expect(page.getByText("Results & methods")).toBeVisible();
    await expect(page.getByText(value!, { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Data hub" }).click();
    await page.getByRole("button", { name: "Features", exact: true }).click();
    await expect(page.getByText("Results & methods")).toBeVisible();
  }
  expect(errors).toEqual([]);
});
