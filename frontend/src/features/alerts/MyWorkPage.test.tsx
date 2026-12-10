import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MyWorkPage } from "./MyWorkPage";
import { USERS, me, renderAt, stubApi } from "../../test-utils";

afterEach(() => vi.unstubAllGlobals());

const RM = { ...me("rm", ["LOAN_READ", "CONTACT_EDIT", "WORK_QUEUE", "ALERT_ACT", "OUTREACH"]) };

function alert(rule: string, extra: Record<string, unknown> = {}) {
  return {
    id: `a-${rule}`,
    loan_id: "c",
    loan_number: "4100-0117",
    borrower: "Verde Canyon Foods Co.",
    rule,
    name: rule === "AL-03" ? "Past grace" : "Maturity approaching",
    anchor: "57",
    severity: "WARNING",
    owner_role: "rm",
    status: "OPEN",
    due_on: "2026-12-15",
    reason: "14 days past due since 1 Dec 2026: 9,785.64 past due.",
    figures: {},
    recommended_action: "Courtesy call and late-notice email",
    opened_on: "2026-12-15",
    closed_on: null,
    snoozed_until: null,
    status_reason: null,
    actioned_by: null,
    outreach_id: null,
    communication_id: null,
    stage: "EARLY_DELINQUENCY",
    ...extra,
  };
}

const CONTACTS = [
  {
    id: "hannah",
    role: "BORROWER_PRIMARY",
    name: "Hannah Okafor",
    organisation: "Verde Canyon Foods Co.",
    title: null,
    email: "hannah.okafor@verdecanyon.example",
    phone: null,
    address: null,
    is_notice: false,
    origin: "EXTRACTED",
    original: null,
    updated_by: null,
    updated_at: null,
    sources: [],
  },
];

const DRAFT = {
  id: "o1",
  loan_id: "c",
  alert_id: "a-AL-03",
  alert_rule: "AL-03",
  status: "DRAFT",
  to_name: "Hannah Okafor",
  to_address: "hannah.okafor@verdecanyon.example",
  subject: "Loan 4100-0117: payment due 1 Dec 2026 is past due",
  body: "Dear Hannah,\n\nThe installment of 9,500.00 due on 1 Dec 2026 is past due.",
  unmatched: [{ value: "9,500.00", start: 35, end: 43, field: "body" }],
  confirmed: [],
  can_send: false,
  model_id: "template",
  prompt_version: "ag04-outreach-v1",
  sent_at: null,
  communication_id: null,
};

describe("MyWorkPage", () => {
  it("lists the role's alerts with why and what to do", async () => {
    stubApi({
      "GET /me": RM,
      "GET /users": USERS,
      "GET /system/as-of": { as_of: "2026-12-15" },
      "GET /alerts": [
        alert("AL-03"),
        alert("AL-07", { anchor: "2027-03-01", status: "SNOOZED", snoozed_until: "2026-12-20" }),
      ],
    });
    renderAt("/work", "/work", <MyWorkPage />);
    expect(
      await screen.findByText(/1 open alert for Relationship manager, 1 snoozed/),
    ).toBeVisible();
    const item = screen.getByTestId("alert-AL-03");
    expect(within(item).getByText(/9,785.64 past due/)).toBeVisible();
    expect(within(item).getByText(/Courtesy call and late-notice email/)).toBeVisible();
    expect(within(item).getByRole("link", { name: "Verde Canyon Foods Co." })).toHaveAttribute(
      "href",
      "/loans/c",
    );
    expect(within(item).getByRole("button", { name: "Dismiss" })).toBeVisible();
  });

  it("blocks send until an unmatched value is confirmed, then sends", async () => {
    const calls = stubApi({
      "GET /me": RM,
      "GET /users": USERS,
      "GET /system/as-of": { as_of: "2026-12-15" },
      "GET /alerts": [alert("AL-03")],
      "GET /loans/c/contacts": CONTACTS,
      "POST /loans/c/outreach/drafts": DRAFT,
      "PATCH /outreach/o1": { ...DRAFT, unmatched: [], confirmed: ["9,500.00"], can_send: true },
      "POST /outreach/o1/send": { ...DRAFT, unmatched: [], status: "SENT", can_send: false },
    });
    renderAt("/work", "/work", <MyWorkPage />);
    fireEvent.click(
      await screen.findByRole("button", { name: "Reach out: AL-03, Verde Canyon Foods Co." }),
    );
    const dialog = screen.getByRole("dialog");
    fireEvent.click(await within(dialog).findByRole("button", { name: "Draft email" }));
    expect(await within(dialog).findByText(/1 value is not in the loan's figures/)).toBeVisible();
    expect(within(dialog).getByRole("button", { name: "Send" })).toBeDisabled();
    fireEvent.click(within(dialog).getByRole("button", { name: "Confirm 9,500.00" }));
    expect(await within(dialog).findByText(/1 confirmed by you/)).toBeVisible();
    fireEvent.click(within(dialog).getByRole("button", { name: "Send" }));
    expect(await within(dialog).findByText("Email sent")).toBeVisible();
    expect(calls.find((c) => c.method === "PATCH")?.body).toMatchObject({ confirm: ["9,500.00"] });
  });

  it("tells other roles there is no queue", async () => {
    stubApi({
      "GET /me": me("auditor", ["LOAN_READ", "AUDIT_READ"]),
      "GET /users": USERS,
      "GET /system/as-of": { as_of: "2026-12-15" },
    });
    renderAt("/work", "/work", <MyWorkPage />);
    expect(await screen.findByText("No work queue for this role")).toBeVisible();
  });
});
