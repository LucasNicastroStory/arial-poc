import { fireEvent, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { LoanSummaryPage } from "./LoanSummaryPage";
import { OPS_ME, me, renderAt, stubApi } from "../../test-utils";

afterEach(() => vi.unstubAllGlobals());

const LOAN = {
  id: "loan-c",
  loan_number: "4100-0117",
  borrower: "Verde Canyon Foods Co.",
  status: "ACTIVE",
  principal: "1250000.00",
  annual_rate: "6.5",
  funding_date: "2022-02-15",
  rm_user_id: "u-rm-01",
  terms: {
    principal: "1250000.00",
    annual_rate: "6.50",
    balloon: "Yes",
    installments: "60",
    maturity_date: "2027-03-01",
  },
  agreement: {},
  contacts: [
    {
      id: "c1",
      role: "BORROWER_PRIMARY",
      name: "Hannah Okafor",
      organisation: "Verde Canyon Foods Co.",
      title: "President",
      email: "hannah.okafor@verdecanyon.example",
      phone: "(480) 555-0161",
      address: null,
    },
  ],
  documents: [],
  ledger_linked: true,
  ledger_transaction_count: 57,
  stage_evaluation: "PENDING",
  intake_id: "i-c",
  activated_at: "2026-12-15T10:00:00Z",
  activated_by: "u-ops-01",
  schedule: [
    {
      number: 1,
      due_date: "2022-04-01",
      opening_balance: "1250000.00",
      payment: "9319.66",
      interest: "6770.83",
      principal: "2548.83",
      closing_balance: "1247451.17",
      interest_pct: "72.65",
      principal_pct: "27.35",
    },
    {
      number: 2,
      due_date: "2027-03-01",
      opening_balance: "1073369.88",
      payment: "1079183.97",
      interest: "5814.09",
      principal: "1073369.88",
      closing_balance: "0.00",
      interest_pct: "0.54",
      principal_pct: "99.46",
    },
  ],
};

describe("loan summary", () => {
  it("shows terms and the schedule, and hides audit from the ops analyst", async () => {
    stubApi({ "GET /me": OPS_ME, "GET /loans/loan-c": LOAN });
    renderAt("/loans/loan-c", "/loans/:id", <LoanSummaryPage />);
    expect(await screen.findByText("Verde Canyon Foods Co.")).toBeInTheDocument();
    expect(screen.getByText("1,079,183.97")).toBeInTheDocument();
    expect(screen.getByText("57 ledger transactions linked", { exact: false })).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "Audit" })).not.toBeInTheDocument();
    expect(screen.queryByText("No payment data")).not.toBeInTheDocument();
  });

  it("warns when there is no payment data and shows the audit tab to the auditor", async () => {
    stubApi({
      "GET /me": me("auditor", ["AUDIT_READ", "LOAN_READ", "AS_OF_WRITE"]),
      "GET /loans/loan-c": { ...LOAN, ledger_linked: false, ledger_transaction_count: 0 },
      "GET /loans/loan-c/audit": [
        {
          id: 1,
          occurred_at: "2026-12-15T10:00:00Z",
          actor_type: "USER",
          actor_id: "u-ops-01",
          action: "INTAKE_STARTED",
          entity: "intake",
          entity_id: "i-c",
          intake_id: "i-c",
          loan_id: null,
          before: null,
          after: {},
          model_id: null,
          model_version: null,
          prompt_version: null,
        },
        {
          id: 2,
          occurred_at: "2026-12-15T10:00:01Z",
          actor_type: "AGENT",
          actor_id: "AG-01",
          action: "DOCUMENT_CLASSIFIED",
          entity: "document",
          entity_id: "d1",
          intake_id: "i-c",
          loan_id: null,
          before: null,
          after: { filename: "note.pdf", doc_type: "PROMISSORY_NOTE", confidence: 0.98 },
          model_id: "recorded",
          model_version: "recorded",
          prompt_version: "ag01-classify-v1",
        },
      ],
    });
    renderAt("/loans/loan-c", "/loans/:id", <LoanSummaryPage />);
    expect(await screen.findByText("No payment data")).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("tab", { name: "Audit" }));
    expect(await screen.findByText("Document classified")).toBeInTheDocument();
    expect(screen.getByText("ag01-classify-v1 · recorded")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Export JSON" })).toBeInTheDocument();
  });
});
