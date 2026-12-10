import { expect, test } from "@playwright/test";

// Demo steps 2 to 5 (04 section 8): Verde Canyon Foods Co. from the queue to an active loan.
test("Loan C: incomplete, late guaranty, two flags, activate", async ({ page }) => {
  await page.goto("/intake");
  const row = page.getByRole("row", { name: /Verde Canyon Foods Co\./ });
  await expect(row).toContainText("1,250,000.00");
  await expect(row).toContainText("6");

  await row.getByRole("button", { name: /Start intake/ }).click();
  await expect(page.getByRole("heading", { name: "Verde Canyon Foods Co." })).toBeVisible();
  await expect(page.getByRole("row")).toHaveCount(7); // header + six PDFs

  let started = Date.now();
  await page.getByRole("button", { name: "Submit" }).click();
  await expect(page.getByText("Package incomplete")).toBeVisible();
  expect(Date.now() - started).toBeLessThan(5000); // recorded mode (plan performance goal)
  await expect(
    page.getByText(
      "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found.",
    ),
  ).toBeVisible();

  await page.getByRole("button", { name: "Add to intake" }).click();
  started = Date.now();
  await page.getByRole("button", { name: "Resubmit" }).click();
  await page.getByRole("link", { name: "Open data review" }).click();
  expect(Date.now() - started).toBeLessThan(5000);

  await expect(page.getByText("2 fields need attention")).toBeVisible();
  const grace = page.getByTestId("flagged-grace_days");
  const insured = page.getByTestId("flagged-insured_name");
  await expect(grace).toContainText("0.84");
  await expect(insured).toContainText("Verde Canyon Food Company");
  await expect(page.getByRole("button", { name: "Activate loan" })).toBeDisabled();

  await grace.getByRole("button", { name: "Grace period" }).first().click();
  await expect(page.getByRole("img", { name: /Promissory_Note\.pdf, page 2/ })).toBeVisible();
  await expect(page.getByTestId("highlight").first()).toBeVisible();

  await grace.getByRole("button", { name: /^Confirm/ }).click();
  await insured.getByRole("button", { name: /^Accept with reason:/ }).click();
  await page.getByLabel("Reason for accepting").fill("Same entity, trade name variant");
  await page.getByRole("button", { name: "Accept", exact: true }).click();
  await expect(page.getByText("All flags resolved")).toBeVisible();

  await page.getByRole("button", { name: "Activate loan" }).click();
  await expect(page.getByRole("heading", { name: "Verde Canyon Foods Co." })).toBeVisible();
  await expect(page.locator(".loan-header")).toContainText("Loan 4100-0117");
  await expect(page.getByText(/balloon 1,079,183.97/)).toBeVisible();
  await expect(page.getByTestId("stage")).toHaveText("Early delinquency");
});
