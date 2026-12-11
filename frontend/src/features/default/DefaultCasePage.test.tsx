import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DefaultCasePage } from "./DefaultCasePage";
import { MyWorkPage } from "../alerts/MyWorkPage";
import { USERS, me, renderAt, stubApi } from "../../test-utils";

afterEach(() => vi.unstubAllGlobals());

const CO = {
  ...me("credit_officer", ["LOAN_READ", "AUDIT_READ", "DEFAULT_DECIDE"]),
  id: "u-co-01",
};
const COL = {
  ...me("collections", ["LOAN_READ", "WORK_QUEUE", "ALERT_ACT", "OUTREACH", "DEFAULT_INITIATE"]),
  id: "u-col-01",
};

const EVIDENCE = {
  as_of: "2026-12-15",
  stage: "DEFAULT_PENDING_APPROVAL",
  dpd: 105,
  lines: [15, 16, 17, 18].map((n) => ({
    number: n,
    due_date: `2026-0${n - 6}-01`,
    amount: "37526.60",
  })),
  installments_amount: "150106.40",
  late_charges: "11257.98",
  total: "161364.38",
  cure_days: 10,
  default_rate: "13.10",
  borrower_notice: { name: "Saguaro", organisation: null, address: "1 Way", email: null },
  guarantors: [{ name: "Guarantor One", organisation: null, address: "2 Way", email: null }],
};

const NOTICE = {
  draft: true,
  notice_date: "2026-12-15",
  borrower_name: "Saguaro Ridge Logistics LLC",
  borrower_address: "1 Way",
  copies: EVIDENCE.guarantors,
  lender_name: "Demo Bank",
  lender_address: "10 Lender St",
  loan_number: "4100-0388",
  note_date: "2023-08-01",
  original_principal: "1500000.00",
  lines: EVIDENCE.lines,
  late_charges: "11257.98",
  total: "161364.38",
  cure_days: 10,
  default_rate: "13.10",
  reservation: "Nothing in this notice waives the Lender's rights.",
  signer_name: "Credit officer, on approval",
  signer_title: "Credit Officer",
  footer: "SYNTHETIC TEMPLATE. NOT LEGAL ADVICE. FOR DEMONSTRATION ONLY",
};

const CASE = {
  id: "k1",
  loan_id: "b",
  loan_number: "4100-0388",
  borrower: "Saguaro Ridge Logistics LLC",
  status: "PENDING_APPROVAL",
  reason: "105 days past due.",
  initiated_by: "u-col-01",
  initiated_by_name: "Tomas Herrera",
  initiated_on: "2026-12-15",
  decided_by: null,
  decided_by_name: null,
  decided_on: null,
  decision_reason: null,
  notice_sent_on: null,
  notice_method: null,
  notice_document_id: null,
  dpd: 105,
  total_past_due: "161364.38",
  stage: "DEFAULT_PENDING_APPROVAL",
  evidence_at_initiation: EVIDENCE,
  evidence_now: EVIDENCE,
  notice: NOTICE,
};

const APPROVED = {
  ...CASE,
  status: "APPROVED",
  stage: "IN_DEFAULT",
  decided_by: "u-co-01",
  decided_by_name: "Priya Raman",
  decided_on: "2026-12-15",
  notice_document_id: "d1",
  notice: { ...NOTICE, draft: false, signer_name: "Priya Raman" },
};

const BASE = { "GET /users": USERS, "GET /system/as-of": { as_of: "2026-12-15" } };

describe("DefaultCasePage", () => {
  it("lets a credit officer who did not initiate approve", async () => {
    const calls = stubApi({
      ...BASE,
      "GET /me": CO,
      "GET /default-cases/k1": CASE,
      "POST /default-cases/k1/decision": APPROVED,
    });
    renderAt("/default-cases/k1", "/default-cases/:id", <DefaultCasePage />);
    expect(await screen.findByText("Opened 15 Dec 2026 by Tomas Herrera")).toBeVisible();
    const notice = screen.getByRole("article", { name: "Draft notice of default" });
    expect(within(notice).getByText(/161,364.38/)).toBeVisible();
    expect(within(notice).getByText(/SYNTHETIC TEMPLATE/)).toBeVisible();
    expect(screen.getByRole("button", { name: "Reject" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Approve default" }));
    await vi.waitFor(() =>
      expect(calls.find((c) => c.method === "POST")?.body).toEqual({
        decision: "APPROVE",
        reason: "",
      }),
    );
  });

  it("hides approve from the initiator and offers withdraw", async () => {
    stubApi({ ...BASE, "GET /me": COL, "GET /default-cases/k1": CASE });
    renderAt("/default-cases/k1", "/default-cases/:id", <DefaultCasePage />);
    expect(await screen.findByRole("button", { name: "Withdraw case" })).toBeVisible();
    expect(screen.queryByRole("button", { name: "Approve default" })).toBeNull();
  });

  it("lets collections mark the notice sent after approval", async () => {
    const calls = stubApi({
      ...BASE,
      "GET /me": COL,
      "GET /default-cases/k1": APPROVED,
      "POST /default-cases/k1/notice-sent": {
        ...APPROVED,
        notice_sent_on: "2026-12-15",
        notice_method: "Certified mail",
      },
    });
    renderAt("/default-cases/k1", "/default-cases/:id", <DefaultCasePage />);
    expect(await screen.findByRole("button", { name: "Download PDF" })).toBeVisible();
    expect(screen.getByRole("article", { name: "Notice of default" })).toBeVisible();
    const form = screen.getByRole("form", { name: "Mark notice sent" });
    await vi.waitFor(() =>
      expect(within(form).getByLabelText("Date sent")).toHaveValue("2026-12-15"),
    );
    fireEvent.click(within(form).getByRole("button", { name: "Mark notice sent" }));
    await vi.waitFor(() =>
      expect(calls.find((c) => c.method === "POST")?.body).toEqual({
        method: "Certified mail",
        sent_on: "2026-12-15",
      }),
    );
  });
});

describe("MyWorkPage for a credit officer", () => {
  it("lists default cases awaiting a decision", async () => {
    stubApi({
      ...BASE,
      "GET /me": CO,
      "GET /default-cases?status=PENDING_APPROVAL": [
        { ...CASE, id: "h", loan_number: "4100-0197", borrower: "Bajada Hospitality Group LLC" },
        CASE,
      ],
    });
    renderAt("/work", "/work", <MyWorkPage />);
    expect(await screen.findByText("2 default cases awaiting a credit officer")).toBeVisible();
    expect(
      screen.getByRole("link", { name: "Open case: Saguaro Ridge Logistics LLC" }),
    ).toHaveAttribute("href", "/default-cases/k1");
  });
});
