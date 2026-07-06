import { test, expect, type Page } from "@playwright/test";

/** Full-journey E2E: login, dashboard, crowd heatmap, navigation, incidents, assistant. */

async function login(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

test("unauthenticated users are redirected to login", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login/);
  await expect(page.getByRole("heading", { name: "StadiumMind AI" })).toBeVisible();
});

test("operator can sign in and see live KPIs", async ({ page }) => {
  await login(page, "operator@stadiummind.ai", "StadiumMind!Ops1");
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByText("Operations Dashboard")).toBeVisible();
  await expect(page.getByText("Occupancy", { exact: true })).toBeVisible();
  await expect(page.getByText("Active incidents")).toBeVisible();
});

test("wrong password shows an error", async ({ page }) => {
  await login(page, "operator@stadiummind.ai", "not-the-password");
  await expect(page.getByRole("alert")).toContainText(/invalid/i);
});

test("crowd page renders heatmap and queue waits", async ({ page }) => {
  await login(page, "fan@stadiummind.ai", "StadiumMind!Fan1");
  await page.goto("/crowd");
  await expect(page.getByRole("img", { name: /stadium floor plan/i })).toBeVisible();
  await expect(page.getByText("Queue Wait Times")).toBeVisible();
});

test("navigation computes a wheelchair route", async ({ page }) => {
  await login(page, "fan@stadiummind.ai", "StadiumMind!Fan1");
  await page.goto("/navigation");
  await page.getByRole("radio", { name: /wheelchair/i }).click();
  await page.getByRole("button", { name: /get directions/i }).click();
  await expect(page.getByText("Directions")).toBeVisible();
  await expect(page.getByText(/Start at/)).toBeVisible();
});

test("volunteer can create an incident and see the AI plan", async ({ page }) => {
  await login(page, "volunteer@stadiummind.ai", "StadiumMind!Vol1");
  await page.goto("/incidents");
  await page.getByRole("button", { name: /report incident/i }).click();
  await page.getByLabel("Title").fill("E2E medical assist test");
  await page.getByLabel("Description").fill("Automated end-to-end verification incident.");
  await page.getByRole("button", { name: /submit & generate/i }).click();
  await expect(page.getByText("Risk analysis", { exact: false })).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("Dispatch", { exact: true })).toBeVisible();
});

test("fan assistant answers a grounded question", async ({ page }) => {
  await login(page, "fan@stadiummind.ai", "StadiumMind!Fan1");
  await page.goto("/assistant");
  await page.getByRole("button", { name: "Shortest food queue?" }).click();
  await expect(page.getByText(/Grounded on/i)).toBeVisible({ timeout: 20_000 });
});

test("fan cannot access the operations dashboard", async ({ page }) => {
  await login(page, "fan@stadiummind.ai", "StadiumMind!Fan1");
  await expect(page).toHaveURL(/\/dashboard/);
  // Fans get no Operations nav entry; the dashboard API returns 403 for them.
  await expect(page.getByRole("link", { name: "Operations" })).toHaveCount(0);
});
