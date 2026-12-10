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

test("queue, intake, data review and loan pages pass axe", async ({ page }) => {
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

  await page.getByRole("link", { name: "Loans" }).click();
  await page.getByRole("link", { name: "4100-0231" }).click();
  await expect(page.getByRole("tab", { name: /Schedule/ })).toBeVisible();
  await check(page);
});
