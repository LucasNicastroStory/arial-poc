import { expect, test } from "@playwright/test";

test("an RM cannot see the queue or start an intake", async ({ page, request }) => {
  await page.goto("/system");
  await page.getByLabel("Acting user").selectOption("u-rm-01");
  await expect(page.getByRole("link", { name: "Intake queue" })).toHaveCount(0);
  await page.goto("/intake");
  await expect(page.getByText("The intake queue is for operations analysts.")).toBeVisible();
  const r = await request.post("/api/v1/intake-queue/L/start", {
    headers: { "X-User-Id": "u-rm-01" },
  });
  expect(r.status()).toBe(403);
  await page.getByLabel("Acting user").selectOption("u-ops-01");
});

test("only the credit officer and auditor see the audit tab", async ({ page }) => {
  await page.goto("/system");
  await page.getByLabel("Acting user").selectOption("u-aud-01");
  await page.getByRole("link", { name: "Portfolio" }).click();
  await page.getByRole("link", { name: "Copperline Fabrication, Inc." }).click();
  await page.getByRole("tab", { name: "Audit" }).click();
  await expect(page.getByText("Loan activated")).toBeVisible();
  await page.getByLabel("Acting user").selectOption("u-ops-01");
  await expect(page.getByRole("tab", { name: "Audit" })).toHaveCount(0);
});
