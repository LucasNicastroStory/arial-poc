import AxeBuilder from "@axe-core/playwright";
import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { actAs } from "./helpers";

const B = "Saguaro Ridge Logistics LLC";

async function axe(page: Page) {
  const r = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(
    r.violations.map(
      (v) => `${v.id}: ${v.help} [${v.nodes.map((n) => n.target.join(" ")).join(", ")}]`,
    ),
  ).toEqual([]);
}

async function loanB(request: APIRequestContext): Promise<string> {
  const r = await request.get("/api/v1/loans", { headers: { "X-User-Id": "u-col-01" } });
  const rows = ((await r.json()) as { rows: { id: string; loan_number: string }[] }).rows;
  const b = rows.find((x) => x.loan_number === "4100-0388");
  if (!b) throw new Error("Loan B is not in the portfolio");
  return b.id;
}

async function alertStatus(request: APIRequestContext, id: string, rule: string) {
  const r = await request.get(`/api/v1/loans/${id}/alerts`, {
    headers: { "X-User-Id": "u-col-01" },
  });
  const rows = (await r.json()) as { rule: string; status: string; due_on: string }[];
  return rows.find((a) => a.rule === rule);
}

// Demo steps 12 to 15 and 17 (04 section 8): default on Loan B, maker-checker, notice, audit.
// Named to run after loan360 and outreach: step 1 needs Loan B still in Default review.
test("Loan B: initiate, approve by a different person, notice, mark sent, audit", async ({
  page,
  request,
}) => {
  const id = await loanB(request);

  // Step 12: collections opens My Work, then Loan B.
  await actAs(page, "u-col-01");
  await page.getByRole("link", { name: "My work" }).click();
  const al06 = page.getByTestId("alert-AL-06").filter({ hasText: B });
  await expect(al06).toBeVisible();
  await al06.getByRole("link", { name: B }).click();
  await expect(page.locator(".loan-header").getByTestId("stage")).toHaveText("Default review");
  await expect(page.locator(".loan-header")).toContainText("105 DPD");
  await expect(page.getByText("161,364.38").first()).toBeVisible();
  const comms = await request.get(`/api/v1/loans/${id}/communications`, {
    headers: { "X-User-Id": "u-col-01" },
  });
  expect(((await comms.json()) as unknown[]).length).toBe(4);
  await page.getByRole("tab", { name: "Timeline" }).click();
  await expect(page.locator(".event-kind", { hasText: /^(Call|Email)$/ })).toHaveCount(4);

  // Step 13: initiate default from the pre-filled evidence and notice preview.
  await page.getByRole("tab", { name: "Default" }).click();
  await expect(page.getByText("Eligible for default")).toBeVisible();
  for (const n of ["#15", "#16", "#17", "#18"]) {
    await expect(page.getByRole("cell", { name: n, exact: true })).toBeVisible();
  }
  const draft = page.getByRole("article", { name: "Draft notice of default" });
  await expect(draft).toContainText("161,364.38");
  await expect(draft).toContainText("11,257.98");
  await expect(draft).toContainText("10 days");
  await expect(draft).toContainText("13.10%");
  await expect(draft).toContainText("SYNTHETIC TEMPLATE");
  await axe(page);
  await page
    .getByLabel("Internal reason (not shown on the notice)")
    .fill("105 days past due, four installments missed, no plan from the borrower.");
  await page.getByRole("button", { name: "Initiate default" }).click();
  await page.getByRole("link", { name: "Open the case" }).click();
  await expect(page.getByTestId("default-status")).toHaveText("Pending approval");
  await expect(page.locator(".loan-header").getByTestId("stage")).toHaveText(
    "Default pending approval",
  );
  await expect(page.getByRole("button", { name: "Approve default" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Withdraw case" })).toBeVisible();
  const caseId = page.url().split("/").pop();
  const r = await request.post(`/api/v1/default-cases/${caseId}/decision`, {
    headers: { "X-User-Id": "u-col-01" },
    data: { decision: "APPROVE", reason: "" },
  });
  expect(r.status()).toBe(403);

  // Step 14: the credit officer sees two pending cases and approves Loan B's.
  await actAs(page, "u-co-01");
  await page.getByRole("link", { name: "My work" }).click();
  await expect(page.getByText("2 default cases awaiting a credit officer")).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Open case: Bajada Hospitality Group LLC" }),
  ).toBeVisible();
  await axe(page);
  await page.getByRole("link", { name: `Open case: ${B}` }).click();
  await axe(page);
  await page.getByRole("button", { name: "Approve default" }).click();
  await expect(page.getByTestId("default-status")).toHaveText("Approved");
  await expect(page.locator(".loan-header").getByTestId("stage")).toHaveText("In default");
  const final = page.getByRole("article", { name: "Notice of default" });
  await expect(final).toContainText("Priya Raman");
  await expect(final).toContainText("15 Dec 2026");
  await expect(page.getByRole("button", { name: "Download PDF" })).toBeVisible();
  expect((await alertStatus(request, id, "AL-06"))?.status).toBe("SUPERSEDED");
  const al10 = await alertStatus(request, id, "AL-10");
  expect([al10?.status, al10?.due_on]).toEqual(["OPEN", "2026-12-17"]);
  await page.getByRole("link", { name: new RegExp(B) }).click();
  await page.getByRole("tab", { name: /^Documents/ }).click();
  await expect(page.getByRole("cell", { name: "Notice of default" })).toBeVisible();

  // Step 15: collections marks the notice sent by certified mail on 15 Dec 2026.
  await actAs(page, "u-col-01");
  await page.getByRole("link", { name: "My work" }).click();
  const al10Item = page.getByTestId("alert-AL-10").filter({ hasText: B });
  await al10Item.getByRole("link", { name: `Open default case: ${B}` }).click();
  const form = page.getByRole("form", { name: "Mark notice sent" });
  await form.getByLabel("Method").selectOption("Certified mail");
  await form.getByLabel("Date sent").fill("2026-12-15");
  await axe(page);
  await form.getByRole("button", { name: "Mark notice sent" }).click();
  await expect(page.getByText("15 Dec 2026 by Certified mail")).toBeVisible();
  expect((await alertStatus(request, id, "AL-10"))?.status).toBe("ACTIONED");

  // Step 17: the auditor reads Loan B's audit timeline and exports it.
  await actAs(page, "u-aud-01");
  await page.goto(`/loans/${id}`);
  await page.getByRole("tab", { name: "Audit" }).click();
  for (const text of [
    "Loan activated",
    "Default initiated",
    "Default approved",
    "Alert superseded",
    "Notice marked sent",
  ]) {
    await expect(page.getByRole("cell", { name: text, exact: true }).first()).toBeVisible();
  }
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export JSON" }).click();
  expect((await download).suggestedFilename()).toBe("audit-4100-0388.json");
  await actAs(page, "u-ops-01");
});
