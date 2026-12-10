import { expect, test } from "@playwright/test";

async function startAndReview(page: import("@playwright/test").Page, borrower: string) {
  await page.goto("/intake");
  await page.getByRole("button", { name: `Start intake for ${borrower}` }).click();
  await page.getByRole("button", { name: "Submit" }).click();
  await page.getByRole("link", { name: "Open data review" }).click();
}

// Demo step 18: the stated installment is corrected and the loan activates.
test("Loan M: correct the stated installment, then activate", async ({ page }) => {
  await startAndReview(page, "Superstition Brewing Company");
  await expect(page.getByText("1 field needs attention")).toBeVisible();
  const card = page.getByTestId("flagged-stated_installment");
  await expect(card).toContainText("16,458.23");
  await expect(card).toContainText("16,548.23");
  await card.getByRole("button", { name: /^Correct/ }).click();
  await page.getByLabel(/Corrected/).fill("16548.23");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("All flags resolved")).toBeVisible();
  await page.getByRole("button", { name: "Activate loan" }).click();
  await expect(page.locator(".loan-header")).toContainText("Loan 4100-0578");
});

// Demo step 19: unsupported terms keep activation disabled; the intake is declined with a reason.
test("Loan N: unsupported terms block activation; decline with a reason", async ({ page }) => {
  await startAndReview(page, "Pinal Agritech LLC");
  await expect(page.getByText("2 fields need attention")).toBeVisible();
  for (const key of ["rate_type", "day_count"]) {
    const card = page.getByTestId(`flagged-${key}`);
    await expect(card.getByRole("button", { name: /^Correct/ })).toBeVisible();
    await expect(card.getByRole("button", { name: /^(Confirm|Accept)/ })).toHaveCount(0);
  }
  await expect(page.getByRole("button", { name: "Activate loan" })).toBeDisabled();
  await page.getByRole("button", { name: "Decline intake" }).click();
  await page.getByLabel("Reason").fill("Variable rate and Actual/360 are out of scope for the POC");
  await page.getByRole("button", { name: "Decline", exact: true }).click();
  await expect(page.getByText("Intake declined")).toBeVisible();
});
