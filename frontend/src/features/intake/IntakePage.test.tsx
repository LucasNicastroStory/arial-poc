import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { IntakePage } from "./IntakePage";
import { intake } from "./fixtures";
import { OPS_ME, renderAt, stubApi } from "../../test-utils";

afterEach(() => vi.unstubAllGlobals());

describe("intake page", () => {
  it("names the missing guaranty and adds the late file with one action", async () => {
    const calls = stubApi({
      "GET /me": OPS_ME,
      "GET /intakes/i-c": intake(),
      "POST /intakes/i-c/late-files": intake({ late_files_available: [] }),
    });
    renderAt("/intakes/i-c", "/intakes/:id", <IntakePage />);
    expect(await screen.findByText("Package incomplete")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText(/VerdeCanyon_Guaranty.pdf \(Guaranty\)/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Add to intake" }));
    await waitFor(() =>
      expect(calls.some((c) => c.method === "POST" && c.path === "/intakes/i-c/late-files")).toBe(
        true,
      ),
    );
  });

  it("shows type review for a low-confidence classification", async () => {
    const docFlag = {
      id: "df",
      code: "LOW_CLASSIFICATION_CONFIDENCE",
      rule: "BR-102",
      message: "x.pdf was classified with confidence 0.62, below 0.80. Confirm or change its type.",
      status: "OPEN" as const,
      resolution: null,
      reason: null,
      resolved_by: null,
      document_id: "d2",
      primary_field_id: null,
      allowed_resolutions: [],
    };
    const calls = stubApi({
      "GET /me": OPS_ME,
      "GET /intakes/i-c": intake({
        status: "CLASSIFICATION_REVIEW",
        completeness: {},
        late_files_available: [],
        document_flags: [docFlag],
      }),
      "PATCH /intakes/i-c/documents/d2": intake({ status: "CLASSIFYING" }),
    });
    renderAt("/intakes/i-c", "/intakes/:id", <IntakePage />);
    expect(await screen.findByText(docFlag.message)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Confirm type" }));
    await waitFor(() => expect(calls.some((c) => c.method === "PATCH")).toBe(true));
    expect((calls.find((c) => c.method === "PATCH")?.body as { doc_type: string }).doc_type).toBe(
      "LOAN_AGREEMENT",
    );
  });

  it("requires a reason to decline", async () => {
    const calls = stubApi({
      "GET /me": OPS_ME,
      "GET /intakes/i-c": intake(),
      "POST /intakes/i-c/decline": intake({ status: "DECLINED", decline_reason: "Out of scope" }),
    });
    renderAt("/intakes/i-c", "/intakes/:id", <IntakePage />);
    fireEvent.click(await screen.findByRole("button", { name: "Decline intake" }));
    const button = screen.getByRole("button", { name: "Decline" });
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Reason"), { target: { value: "Out of scope" } });
    fireEvent.click(button);
    await waitFor(() => expect(calls.some((c) => c.path === "/intakes/i-c/decline")).toBe(true));
  });
});
