import { expect, test } from "@playwright/test";

test("system page shows four healthy components, the as-of date and the seed users", async ({
  page,
}) => {
  await page.goto("/system");
  await expect(page.getByText("All components up")).toBeVisible();
  await expect(page.getByTestId("as-of")).toHaveText("15 Dec 2026");
  for (const name of ["Web app", "Service", "Database", "Mail catcher"]) {
    await expect(page.getByTestId(`health-${name}`)).toContainText("Up");
  }
  await expect(page.getByText("5 loaded")).toBeVisible();
});

test("the app opens on the intake queue for the ops analyst", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/intake$/);
  await expect(page.getByRole("heading", { name: "Intake queue" })).toBeVisible();
});
