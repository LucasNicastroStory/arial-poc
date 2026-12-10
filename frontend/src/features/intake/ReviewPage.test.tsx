import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ReviewPage } from "./ReviewPage";
import { field, flag, intake } from "./fixtures";
import { OPS_ME, renderAt, stubApi } from "../../test-utils";

afterEach(() => vi.unstubAllGlobals());

const GRACE = field();
const INSURED = field({
  id: "y",
  document_id: "d5",
  doc_type: "INSURANCE_CERTIFICATE",
  filename: "VerdeCanyon_Certificate_of_Insurance.pdf",
  key: "insured_name",
  label: "Insured",
  value_type: "text",
  value: "Verde Canyon Food Company",
  original_value: "Verde Canyon Food Company",
  confidence: 0.96,
  page: 1,
  source_text: "INSURED: Verde Canyon Food Company",
  flags: [
    flag({
      id: "f2",
      code: "INSURED_NAME_MISMATCH",
      rule: "BR-103(f)",
      message: 'Insured name "Verde Canyon Food Company" does not match the borrower.',
      primary_field_id: "y",
    }),
  ],
});
const PLAIN = field({
  id: "z",
  key: "principal",
  label: "Principal",
  value_type: "money",
  value: "1250000.00",
  original_value: "1250000.00",
  confidence: 0.95,
  page: 1,
  flags: [],
});
const REVIEW = intake({
  status: "DATA_REVIEW",
  completeness: {},
  late_files_available: [],
  open_flags: 2,
});

describe("data review", () => {
  it("lists flags first, shows the source page, and blocks activation", async () => {
    stubApi({
      "GET /me": OPS_ME,
      "GET /intakes/i-c": REVIEW,
      "GET /intakes/i-c/fields": [GRACE, INSURED, PLAIN],
      "GET /documents/d1/pages/2": new Blob(["png"]),
    });
    renderAt("/intakes/i-c/review", "/intakes/:id/review", <ReviewPage />);
    expect(await screen.findByText("2 fields need attention")).toBeInTheDocument();
    expect(screen.getByTestId("flagged-grace_days")).toBeInTheDocument();
    expect(screen.getByTestId("flagged-insured_name")).toBeInTheDocument();
    expect(screen.queryByTestId("flagged-principal")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Activate loan" })).toBeDisabled();
    expect(
      await screen.findByAltText("VerdeCanyon_Promissory_Note.pdf, page 2"),
    ).toBeInTheDocument();
    expect(screen.getAllByTestId("highlight")).toHaveLength(1);
  });

  it("confirms, and accepts only with a reason", async () => {
    const calls = stubApi({
      "GET /me": OPS_ME,
      "GET /intakes/i-c": REVIEW,
      "GET /intakes/i-c/fields": [GRACE, INSURED, PLAIN],
      "GET /documents/d1/pages/2": new Blob(["png"]),
      "POST /intakes/i-c/flags/f1/resolve": [
        {
          ...GRACE,
          flags: [flag({ status: "RESOLVED", resolution: "CONFIRMED", resolved_by: "u-ops-01" })],
        },
        INSURED,
        PLAIN,
      ],
      "POST /intakes/i-c/flags/f2/resolve": [GRACE, INSURED, PLAIN],
    });
    renderAt("/intakes/i-c/review", "/intakes/:id/review", <ReviewPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Confirm grace period (days)" }));
    await waitFor(() =>
      expect(calls.some((c) => c.path === "/intakes/i-c/flags/f1/resolve")).toBe(true),
    );
    const card = screen.getByTestId("flagged-insured_name");
    fireEvent.click(within(card).getByRole("button", { name: "Accept insured with a reason" }));
    const accept = within(card).getByRole("button", { name: "Accept" });
    expect(accept).toBeDisabled();
    fireEvent.change(within(card).getByLabelText("Reason for accepting"), {
      target: { value: "Same entity, trade name variant" },
    });
    fireEvent.click(accept);
    await waitFor(() => {
      const call = calls.find((c) => c.path === "/intakes/i-c/flags/f2/resolve");
      expect(call?.body).toEqual({ action: "ACCEPT", reason: "Same entity, trade name variant" });
    });
  });

  it("offers only Correct for an unsupported term", async () => {
    const rate = field({
      id: "r",
      key: "rate_type",
      label: "Rate type",
      value_type: "text",
      value: "Variable (1-month SOFR + 2.75%)",
      confidence: 0.96,
      flags: [
        flag({
          id: "u1",
          code: "UNSUPPORTED",
          rule: "BR-104",
          message: "Rate type is not supported.",
          allowed_resolutions: ["CORRECT"],
          primary_field_id: "r",
        }),
      ],
    });
    stubApi({
      "GET /me": OPS_ME,
      "GET /intakes/i-c": REVIEW,
      "GET /intakes/i-c/fields": [rate],
      "GET /documents/d1/pages/2": new Blob(["png"]),
    });
    renderAt("/intakes/i-c/review", "/intakes/:id/review", <ReviewPage />);
    const card = await screen.findByTestId("flagged-rate_type");
    expect(within(card).getByRole("button", { name: "Correct rate type" })).toBeInTheDocument();
    expect(within(card).queryByRole("button", { name: /Confirm|Accept/ })).not.toBeInTheDocument();
    expect(within(card).getByText(/Unsupported terms cannot be accepted/)).toBeInTheDocument();
  });
});
