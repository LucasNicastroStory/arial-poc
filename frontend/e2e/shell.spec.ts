import { expect, test } from "@playwright/test";

test("shell page shows four healthy components, the as-of date and the seed users", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByRole("status")).toHaveText("All components up");
  await expect(page.getByTestId("as-of")).toHaveText("15 Dec 2026");
  for (const name of ["Web app", "Service", "Database", "Mail catcher"]) {
    await expect(page.getByTestId(`health-${name}`)).toContainText("Up");
  }
  await expect(page.getByRole("row")).toHaveCount(6); // header + five users
  await expect(page.getByText("5 loaded")).toBeVisible();
});
