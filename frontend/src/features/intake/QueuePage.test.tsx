import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { QueuePage } from "./QueuePage";
import { OPS_ME, me, renderAt, stubApi } from "../../test-utils";

const QUEUE = [
  {
    key: "C",
    borrower: "Verde Canyon Foods Co.",
    loan_number: "4100-0117",
    principal: "1250000.00",
    pdf_count: 6,
    received: "2026-12-14",
    source: "Closing team (Tempe)",
    note: "Guaranty to follow from borrower counsel",
    state: "WAITING",
    intake_id: null,
    intake_status: null,
    loan_id: null,
  },
  {
    key: "L",
    borrower: "Tonto Basin Timber Co.",
    loan_number: "4100-0561",
    principal: "640000.00",
    pdf_count: 5,
    received: "2026-12-14",
    source: "Closing team (Payson)",
    note: null,
    state: "IN_PROGRESS",
    intake_id: "i-l",
    intake_status: "DATA_REVIEW",
    loan_id: null,
  },
  {
    key: "P",
    borrower: "Salt River Print Works Inc.",
    loan_number: "4100-0615",
    principal: "720000.00",
    pdf_count: 7,
    received: "2026-12-09",
    source: "Portfolio acquisition batch 7",
    note: null,
    state: "ACTIVATED",
    intake_id: "i-p",
    intake_status: "ACTIVE",
    loan_id: "loan-p",
  },
];

afterEach(() => vi.unstubAllGlobals());

describe("intake queue", () => {
  it("lists packages with their state and starts one", async () => {
    const calls = stubApi({
      "GET /me": OPS_ME,
      "GET /intake-queue": QUEUE,
      "POST /intake-queue/C/start": { id: "new-intake" },
    });
    renderAt("/intake", "/intake", <QueuePage />);
    expect(await screen.findByText("Verde Canyon Foods Co.")).toBeInTheDocument();
    expect(screen.getByText("1,250,000.00")).toBeInTheDocument();
    expect(screen.getAllByText("14 Dec 2026")).toHaveLength(2);
    expect(screen.getByText("Data review")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View loan" })).toHaveAttribute(
      "href",
      "/loans/loan-p",
    );
    fireEvent.click(
      screen.getByRole("button", { name: "Start intake for Verde Canyon Foods Co." }),
    );
    await waitFor(() =>
      expect(calls.some((c) => c.method === "POST" && c.path === "/intake-queue/C/start")).toBe(
        true,
      ),
    );
    expect(calls.find((c) => c.method === "POST")?.headers["Idempotency-Key"]).toBeTruthy();
    expect(await screen.findByText("navigated")).toBeInTheDocument();
  });

  it("is not shown to roles without intake access", async () => {
    stubApi({ "GET /me": me("rm", ["LOAN_READ"]) });
    renderAt("/intake", "/intake", <QueuePage />);
    expect(
      await screen.findByText("The intake queue is for operations analysts."),
    ).toBeInTheDocument();
  });
});
