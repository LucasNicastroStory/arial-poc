import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { actAs, ensureLoanC } from "./helpers";

const MAILPIT = "http://127.0.0.1:8025/api/v1";

async function axe(page: import("@playwright/test").Page) {
  const r = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(
    r.violations.map(
      (v) => `${v.id}: ${v.help} [${v.nodes.map((n) => n.target.join(" ")).join(", ")}]`,
    ),
  ).toEqual([]);
}

// Demo steps 6, 9, 10 and 11, as the RM.
test("RM works Loan C's alerts: email from AL-03, call on AL-07", async ({ page, request }) => {
  const id = await ensureLoanC(request);
  await request.delete(`${MAILPIT}/messages`);
  await actAs(page, "u-rm-01");
  await page.getByRole("link", { name: "My work" }).click();
  await expect(page.getByRole("heading", { name: "My work" })).toBeVisible();
  const c03 = page.getByTestId("alert-AL-03").filter({ hasText: "Verde Canyon Foods Co." });
  await expect(c03).toBeVisible();
  await expect(page.getByTestId("alert-AL-07").filter({ hasText: "Verde Canyon" })).toBeVisible();
  await expect(page.getByTestId("alert-AL-08").filter({ hasText: "Copperline" })).toBeVisible();
  await axe(page);

  // Step 9: reach out to Hannah Okafor.
  await c03.getByRole("button", { name: /^Reach out/ }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByLabel("Recipient")).toContainText("Hannah Okafor");
  await dialog.getByRole("button", { name: "Draft email" }).click();
  const body = dialog.getByLabel("Body");
  await expect(body).toHaveValue(/9,319\.66 due on 1 Dec 2026/);
  await expect(body).toHaveValue(/465\.98/);
  await expect(dialog.getByText(/Every amount and date matches/)).toBeVisible();
  await axe(page);
  await dialog.getByRole("button", { name: "Send" }).click();
  await expect(dialog.getByText("Email sent")).toBeVisible();
  await dialog.getByRole("button", { name: "Done" }).click();

  // Step 10: the email is in the mail catcher; AL-03 is actioned and on the timeline.
  const messages = (await (await request.get(`${MAILPIT}/messages`)).json()) as {
    messages: { To: { Address: string }[]; Subject: string }[];
  };
  expect(messages.messages[0]?.To[0]?.Address).toBe("hannah.okafor@verdecanyon.example");
  expect(messages.messages[0]?.Subject).toContain("4100-0117");
  await page.goto(`/loans/${id}`);
  await page.getByText("Closed alerts").click();
  await expect(page.getByTestId("alert-AL-03")).toContainText("Actioned");

  // Step 11: log a call on AL-07.
  await page.getByRole("button", { name: /^Log call: AL-07/ }).click();
  const call = page.getByRole("dialog");
  await call.getByLabel("Outcome").selectOption("REACHED");
  await call.getByLabel("Notes").fill("Wants to discuss renewal in January");
  await call.getByRole("button", { name: "Log call" }).click();
  await expect(call.getByText("Call logged")).toBeVisible();
  await call.getByRole("button", { name: "Done" }).click();
  await page.getByRole("tab", { name: "Timeline" }).click();
  await expect(page.getByText("Wants to discuss renewal in January")).toBeVisible();
  await expect(page.getByText(/^Email: Loan 4100-0117/)).toBeVisible();
  await axe(page);
});

test("collections sees CRITICAL default reviews first and cannot dismiss them", async ({
  page,
}) => {
  await actAs(page, "u-col-01");
  await page.goto("/work");
  const first = page.locator(".alert-item").first();
  await expect(first).toContainText("Critical");
  await expect(first).toContainText("AL-06");
  await expect(first.getByRole("button", { name: "Dismiss" })).toHaveCount(0);
  await expect(first.getByRole("button", { name: "Snooze" })).toBeVisible();
});

// Demo step 16: time travel to 12 Jan 2027, then back.
test("as-of 12 Jan 2027 moves Loan C to Delinquent with AL-04", async ({ page, request }) => {
  const id = await ensureLoanC(request);
  await actAs(page, "u-rm-01");
  await page.getByRole("button", { name: "Change" }).click();
  await page.getByLabel("New as-of date").fill("2027-01-12");
  await page.getByRole("button", { name: "Set" }).click();
  await expect(page.getByTestId("as-of")).toHaveText("12 Jan 2027");
  await page.goto(`/loans/${id}`);
  await expect(page.getByTestId("stage")).toHaveText("Delinquent");
  await expect(page.getByTestId("alert-AL-04")).toBeVisible();
  await page.getByRole("button", { name: "Change" }).click();
  await page.getByLabel("New as-of date").fill("2026-12-15");
  await page.getByRole("button", { name: "Set" }).click();
  await expect(page.getByTestId("as-of")).toHaveText("15 Dec 2026");
  await actAs(page, "u-ops-01");
});
