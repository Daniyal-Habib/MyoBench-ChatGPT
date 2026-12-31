import { expect, test } from "@playwright/test";

const workspace = "/#Settings";

test("shows a counts-only audit, privacy scope and restricted schema on mobile", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(workspace);
  // The shell waits for the initial settings and device probe on a cold start.
  await expect(
    page.getByRole("heading", { name: "Workspace audit" }),
  ).toBeVisible({ timeout: 25000 });
  await expect(
    page.getByText("Integrity failures", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText("myobench mcp --audit-only")).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Audit OpenAPI" }),
  ).toHaveAttribute("href", "/api/v1/delivery/audit/openapi.json");
  await page.getByText("Research scope and privacy").click();
  await expect(page.getByText(/cannot control a provider/)).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
