import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

/**
 * Automated WCAG 2.1 AA scans (axe-core) across every module.
 * Any serious or critical violation fails the build.
 */

async function login(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/dashboard/);
}

async function expectNoSeriousViolations(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(
    serious,
    serious.map((v) => `${v.id}: ${v.description} (${v.nodes.length} nodes)`).join("\n")
  ).toEqual([]);
}

test("login page passes WCAG AA scan", async ({ page }) => {
  await page.goto("/login");
  await expectNoSeriousViolations(page);
});

for (const route of ["/dashboard", "/crowd", "/navigation", "/incidents", "/insights"]) {
  test(`${route} passes WCAG AA scan`, async ({ page }) => {
    await login(page, "operator@stadiummind.ai", "StadiumMind!Ops1");
    await page.goto(route);
    await page.waitForLoadState("networkidle");
    await expectNoSeriousViolations(page);
  });
}

test("keyboard-only user can reach the primary navigation", async ({ page }) => {
  await login(page, "operator@stadiummind.ai", "StadiumMind!Ops1");
  await page.keyboard.press("Tab"); // skip-navigation link receives focus first
  const skipLink = page.locator(".skip-link");
  await expect(skipLink).toBeFocused();
});
