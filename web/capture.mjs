// Capture aggregate sales from the local Olist report.
import { chromium } from "playwright";
import { execFileSync } from "node:child_process";
const token = execFileSync(
  "docker",
  [
    "compose",
    "exec",
    "-T",
    "api",
    "python",
    "-m",
    "retailiq",
    "token",
    "viewer",
  ],
  { encoding: "utf8" },
).trim();
const browser = await chromium.launch();
try {
  const page = await browser.newPage({
    viewport: { width: 1360, height: 910 },
  });
  await page.goto("http://127.0.0.1:3210");
  await page.getByLabel("Access token").fill(token);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByText("Monthly merchandise sales").waitFor();
  await page.getByText("Olist Brazil · BRL").waitFor();
  await page.waitForTimeout(1800);
  await page.screenshot({ path: "docs/overview.png" });
} finally {
  await browser.close();
}
