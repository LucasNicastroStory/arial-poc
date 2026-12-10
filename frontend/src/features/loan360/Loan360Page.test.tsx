import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Loan360Page } from "./Loan360Page";
import { LOAN_C, SCHEDULE_C } from "./fixtures";
import { USERS, me, renderAt, stubApi } from "../../test-utils";

afterEach(() => vi.unstubAllGlobals());

const RM_ME = me("rm", ["AS_OF_WRITE", "CONTACT_EDIT", "LOAN_READ"]);
const BRIEF = {
  as_of: "2026-12-15",
  model_id: "template",
  prompt_version: "ag03-brief-v1",
  generated_at: "2026-12-10T10:00:00Z",
  dropped: 0,
  points: [
    {
      text: "Stage: Early delinquency. 14 days past due: 9,785.64 is past due.",
      sources: [{ kind: "figure", ref: "figures.stage", label: "Journey stage" }],
    },
    {
      text: "Verde Canyon Foods Co. borrowed 1,250,000.00.",
      sources: [
        {
          kind: "document",
          ref: "f1",
          label: "Verde_Canyon_Promissory_Note.pdf, page 1",
          document_id: "doc-note",
          page: 1,
        },
      ],
    },
  ],
};
const PAYOFF = {
  as_of: "2026-12-15",
  outstanding_principal: "1083773.69",
  unpaid_scheduled_interest: "5870.44",
  per_diem: "195.68",
  days_accrued: 14,
  accrued_interest: "2739.52",
  unpaid_late_charges: "465.98",
  total: "1092849.63",
  label: "Estimate. Confirm with the servicing system before quoting.",
};
const CONTACTS = [
  {
    id: "c1",
    role: "BORROWER_PRIMARY",
    name: "Hannah Okafor",
    organisation: "Verde Canyon Foods Co.",
    title: "President",
    email: "hannah.okafor@verdecanyon.example",
    phone: "(480) 555-0161",
    address: null,
    is_notice: false,
    origin: "EXTRACTED",
    original: null,
    updated_by: null,
    updated_at: null,
    sources: [],
  },
  {
    id: "c2",
    role: "NOTICE_BORROWER",
    name: null,
    organisation: "Verde Canyon Foods Co.",
    title: null,
    email: "notices@verdecanyon.example",
    phone: null,
    address: "1 Canyon Rd, Cottonwood, AZ",
    is_notice: true,
    origin: "EXTRACTED",
    original: null,
    updated_by: null,
    updated_at: null,
    sources: [],
  },
];

function stub(meBody = RM_ME, extra: Record<string, unknown> = {}) {
  return stubApi({
    "GET /me": meBody,
    "GET /users": USERS,
    "GET /loans/c": LOAN_C,
    "GET /loans/c/brief": BRIEF,
    "GET /loans/c/payoff": PAYOFF,
    "GET /loans/c/schedule": SCHEDULE_C,
    "GET /loans/c/contacts": CONTACTS,
    "GET /documents/doc-note/pages/2": new Blob(["png"]),
    "GET /documents/doc-note/pages/1": new Blob(["png"]),
    ...extra,
  });
}

describe("Loan360Page", () => {
  it("shows the header, key figures, payoff and a sourced brief (demo step 7)", async () => {
    stub();
    renderAt("/loans/c", "/loans/:id", <Loan360Page />);
    expect(await screen.findByRole("heading", { name: "Verde Canyon Foods Co." })).toBeVisible();
    expect(screen.getByTestId("stage")).toHaveTextContent("Early delinquency");
    expect(screen.getByText("RM Dana Whitfield")).toBeInTheDocument();
    expect(screen.getAllByText("9,785.64")[0]).toBeInTheDocument();
    expect(screen.getAllByText("1,092,849.63").length).toBeGreaterThan(0);
    expect(screen.getByText(/balloon 1,079,183.97/)).toBeInTheDocument();
    expect(screen.getByText("No contact recorded")).toBeInTheDocument();
    expect(
      await screen.findByText("Estimate. Confirm with the servicing system before quoting."),
    ).toBeInTheDocument();
    expect(await screen.findByText(/9,785.64 is past due/)).toBeInTheDocument();
    expect(screen.getByText("Journey stage")).toBeInTheDocument();
  });

  it("opens a term's source page with the text highlighted (FR-203)", async () => {
    stub();
    renderAt("/loans/c", "/loans/:id", <Loan360Page />);
    fireEvent.click(
      await screen.findByRole("button", {
        name: "Promissory note, p. 2: source of Grace period (days)",
      }),
    );
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText(/ten \(10\) days/)).toBeInTheDocument();
    expect(await within(dialog).findByTestId("highlight")).toBeInTheDocument();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("shows the schedule with statuses, the balloon and the chart (demo step 8)", async () => {
    stub();
    renderAt("/loans/c", "/loans/:id", <Loan360Page />);
    fireEvent.click(await screen.findByRole("tab", { name: "Schedule" }));
    expect(await screen.findByText("Paid late")).toBeInTheDocument();
    expect(screen.getByText("Past due")).toBeInTheDocument();
    expect(screen.getAllByText("Balloon").length).toBeGreaterThan(0);
    expect(screen.getByText("379,043.91")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /balloon of 1,079,183.97/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Export CSV" })).toBeEnabled();
  });

  it("lets an RM edit a contact; viewers get no edit controls", async () => {
    const calls = stub(RM_ME, {
      "PATCH /loans/c/contacts/c1": () => ({ ...CONTACTS[0], phone: "(480) 555-0199" }),
    });
    renderAt("/loans/c", "/loans/:id", <Loan360Page />);
    fireEvent.click(await screen.findByRole("tab", { name: "Contacts" }));
    expect(await screen.findByText("Formal notices")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Edit Hannah Okafor" }));
    fireEvent.change(screen.getByLabelText("Phone"), { target: { value: "(480) 555-0199" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    await vi.waitFor(() =>
      expect(calls.find((c) => c.method === "PATCH")?.body).toEqual({ phone: "(480) 555-0199" }),
    );
  });

  it("hides contact editing from the credit officer", async () => {
    stub(me("credit_officer", ["AS_OF_WRITE", "AUDIT_READ", "LOAN_READ"]));
    renderAt("/loans/c", "/loans/:id", <Loan360Page />);
    fireEvent.click(await screen.findByRole("tab", { name: "Contacts" }));
    expect(await screen.findByText("Hannah Okafor")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Edit/ })).toBeNull();
    expect(screen.queryByRole("button", { name: "Add contact" })).toBeNull();
    expect(screen.getByRole("tab", { name: "Audit" })).toBeInTheDocument();
  });

  it("warns when there is no payment data (FR-211)", async () => {
    stub(RM_ME, { "GET /loans/c": { ...LOAN_C, ledger_found: false } });
    renderAt("/loans/c", "/loans/:id", <Loan360Page />);
    expect(await screen.findByText("No payment data")).toBeInTheDocument();
  });
});
