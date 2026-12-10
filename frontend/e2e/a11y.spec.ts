import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// NFR-07: WCAG 2.1 AA on the key screens.
async function check(page: import("@playwright/test").Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(
    results.violations.map(
      (v) => `${v.id}: ${v.help} [${v.nodes.map((n) => n.target.join(" ")).join(", ")}]`,
    ),
  ).toEqual([]);
}

test("queue, intake, data review, portfolio and Loan 360 pages pass axe", async ({ page }) => {
  await page.goto("/intake");
  await expect(page.getByRole("heading", { name: "Intake queue" })).toBeVisible();
  await check(page);

  await page
    .getByRole("button", { name: "Start intake for Cave Creek Fitness Clubs Inc." })
    .click();
  await expect(page.getByRole("button", { name: "Submit" })).toBeVisible();
  await check(page);

  await page.getByRole("button", { name: "Submit" }).click();
  await page.getByRole("link", { name: "Open data review" }).click();
  await expect(page.getByText("1 field needs attention")).toBeVisible();
  await check(page);

  await page.getByRole("link", { name: "Portfolio" }).click();
  await expect(page.getByRole("heading", { name: "Portfolio" })).toBeVisible();
  await check(page);
  await page.getByRole("link", { name: "Copperline Fabrication, Inc." }).click();
  await expect(page.getByRole("heading", { name: "Loan brief" })).toBeVisible();
  await expect(page.getByRole("listitem").first()).toBeVisible();
  await check(page);
  for (const tab of ["Schedule", "Payments", "Contacts", "Documents"]) {
    await page.getByRole("tab", { name: new RegExp(`^${tab}`) }).click();
    await expect(page.getByRole("tab", { name: new RegExp(`^${tab}`) })).toHaveAttribute(
      "aria-selected",
      "true",
    );
    await page.waitForLoadState("networkidle");
    await check(page);
  }
  await page.getByRole("tab", { name: "Overview" }).click();
  await page.getByRole("button", { name: /source of Principal$/ }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await check(page);
});
