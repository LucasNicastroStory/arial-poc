import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

const OPS = { "X-User-Id": "u-ops-01" };

type Body = Record<string, unknown>;

async function json(r: Awaited<ReturnType<APIRequestContext["get"]>>): Promise<Body> {
  expect(r.ok(), await r.text()).toBeTruthy();
  return (await r.json()) as Body;
}

/** Loan C must be active for demo steps 7 and 8. Activate it through the API if needed. */
async function ensureLoanC(request: APIRequestContext): Promise<string> {
  const portfolio = await json(await request.get("/api/v1/loans", { headers: OPS }));
  const rows = portfolio.rows as { id: string; loan_number: string }[];
  const found = rows.find((r) => r.loan_number === "4100-0117");
  if (found) return found.id;
  const wait = async (id: string) => {
    for (let i = 0; i < 50; i++) {
      const it = await json(await request.get(`/api/v1/intakes/${id}`, { headers: OPS }));
      if (!it.processing) return it;
      await new Promise((r) => setTimeout(r, 200));
    }
    throw new Error("intake did not finish");
  };
  const intake = await json(await request.post("/api/v1/intake-queue/C/start", { headers: OPS }));
  const id = intake.id as string;
  await request.post(`/api/v1/intakes/${id}/submit`, { headers: OPS });
  await wait(id);
  await request.post(`/api/v1/intakes/${id}/late-files`, { headers: OPS });
  await request.post(`/api/v1/intakes/${id}/submit`, { headers: OPS });
  await wait(id);
  const fields = (await (
    await request.get(`/api/v1/intakes/${id}/fields`, { headers: OPS })
  ).json()) as { flags: { id: string; code: string; status: string }[] }[];
  for (const f of fields.flatMap((x) => x.flags).filter((x) => x.status === "OPEN")) {
    const data =
      f.code === "LOW_CONFIDENCE"
        ? { action: "CONFIRM" }
        : { action: "ACCEPT", reason: "Same entity, trade name variant" };
    await request.post(`/api/v1/intakes/${id}/flags/${f.id}/resolve`, { headers: OPS, data });
  }
  const loan = await json(await request.post(`/api/v1/intakes/${id}/activate`, { headers: OPS }));
  return loan.id as string;
}

async function actAs(page: Page, user: string) {
  await page.goto("/system");
  await page.getByLabel("Acting user").selectOption(user);
}

// Demo step 1: the portfolio, with every journey stage present.
test("portfolio lists the loans across every stage, filters and sorts", async ({ page }) => {
  await actAs(page, "u-ops-01");
  await page.getByRole("link", { name: "Portfolio" }).click();
  await expect(page.getByRole("heading", { name: "Portfolio" })).toBeVisible();
  await expect(page.getByText(/packages? ready to intake/)).toBeVisible();
  const table = page.getByRole("table");
  for (const stage of [
    "Paid off",
    "In default",
    "Default pending approval",
    "Default review",
    "Delinquent",
    "Early delinquency",
    "Maturing",
    "Onboarding",
    "Performing",
  ]) {
    await expect(table.getByText(stage, { exact: true }).first()).toBeVisible();
  }
  await page.getByLabel("Journey stage").selectOption("DELINQUENT");
  await expect(table.getByRole("row")).toHaveCount(3);
  await expect(table).toContainText("4100-0264");
  await expect(table).toContainText("4100-0333");
  await page.getByLabel("Journey stage").selectOption("");
  await page.getByRole("button", { name: /^DPD/ }).click();
  await expect(table.getByRole("row").nth(1)).toContainText("Agua Fria Plastics Inc.");
});

// Demo steps 7 and 8: Loan C's Loan 360 and schedule as the RM.
test("Loan C Loan 360 and schedule match the demo script", async ({ page, request }) => {
  const id = await ensureLoanC(request);
  await actAs(page, "u-rm-01");
  await page.goto(`/loans/${id}`);
  await expect(page.getByRole("heading", { name: "Verde Canyon Foods Co." })).toBeVisible();
  await expect(page.getByTestId("stage")).toHaveText("Early delinquency");
  await expect(page.locator(".loan-header")).toContainText("14 DPD");
  const figures = page.locator("dl.figures").first();
  await expect(figures).toContainText("9,785.64");
  await expect(figures).toContainText("1,092,849.63");
  await expect(figures).toContainText("balloon 1,079,183.97");
  await expect(figures).toContainText("76");
  const brief = page.locator(".brief-points li");
  await expect(brief.first()).toBeVisible();
  expect(await brief.count()).toBeGreaterThanOrEqual(5);
  await page.getByRole("button", { name: /source of Grace period/ }).click();
  await expect(page.getByRole("dialog").getByTestId("highlight").first()).toBeVisible();
  await page.getByRole("button", { name: "Close" }).click();

  await page.getByRole("tab", { name: "Schedule" }).click();
  const rows = page.locator("table.schedule tbody tr");
  await expect(rows).toHaveCount(60);
  await expect(rows.nth(49)).toContainText("Paid late");
  await expect(rows.nth(56)).toContainText("Past due");
  await expect(rows.nth(59)).toContainText("Balloon");
  await expect(page.getByRole("img", { name: /balloon of 1,079,183.97/ })).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export CSV" }).click();
  expect((await download).suggestedFilename()).toBe("schedule_4100-0117_2026-12-15.csv");
});

test("an RM edits a contact and the original is kept", async ({ page }) => {
  await actAs(page, "u-rm-01");
  await page.getByRole("link", { name: "Portfolio" }).click();
  await page.getByRole("link", { name: "Copperline Fabrication, Inc." }).click();
  await page.getByRole("tab", { name: "Contacts" }).click();
  await page.getByRole("button", { name: "Edit Elena Vasquez" }).click();
  await page.getByLabel("Phone").fill("(480) 555-0199");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("(480) 555-0199")).toBeVisible();
  await expect(page.getByText(/Extracted: phone \(480\) 555-0123/)).toBeVisible();
  await actAs(page, "u-ops-01");
});
