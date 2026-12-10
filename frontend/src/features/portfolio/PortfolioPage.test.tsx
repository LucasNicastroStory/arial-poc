import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PortfolioPage } from "./PortfolioPage";
import { PORTFOLIO } from "../loan360/fixtures";
import { OPS_ME, USERS, me, renderAt, stubApi } from "../../test-utils";

afterEach(() => vi.unstubAllGlobals());

function rowsText() {
  return screen
    .getAllByRole("row")
    .slice(1)
    .map((r) => within(r).getAllByRole("cell")[1]?.textContent);
}

describe("PortfolioPage", () => {
  it("lists loans with stage, DPD and the queue banner, and filters and sorts", async () => {
    stubApi({ "GET /me": OPS_ME, "GET /users": USERS, "GET /loans": PORTFOLIO });
    renderAt("/loans", "/loans", <PortfolioPage />);
    expect(await screen.findByText("6 packages ready to intake")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the intake queue" })).toBeInTheDocument();
    expect(screen.getByText("4,047,117.99")).toBeInTheDocument();
    expect(screen.getByText("Figures as of")).toBeInTheDocument();
    // default sort: by stage, most severe first
    expect(rowsText()).toEqual(["4100-0141", "4100-0264", "4100-0231"]);

    fireEvent.click(screen.getByRole("button", { name: /^DPD/ }));
    expect(rowsText()).toEqual(["4100-0141", "4100-0264", "4100-0231"]);
    fireEvent.click(screen.getByRole("button", { name: /^DPD/ }));
    expect(rowsText()).toEqual(["4100-0231", "4100-0264", "4100-0141"]);

    fireEvent.change(screen.getByLabelText("Journey stage"), { target: { value: "DELINQUENT" } });
    expect(rowsText()).toEqual(["4100-0264"]);
    fireEvent.change(screen.getByLabelText("Journey stage"), { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("RM"), { target: { value: "u-rm-02" } });
    expect(rowsText()).toEqual(["4100-0264"]);
    fireEvent.change(screen.getByLabelText("RM"), { target: { value: "" } });
    fireEvent.click(screen.getByLabelText("Has open alerts"));
    expect(rowsText()).toEqual(["4100-0264"]);
    expect(screen.getByRole("link", { name: "Gila River Builders Supply Co." })).toHaveAttribute(
      "href",
      "/loans/g",
    );
  });

  it("does not link the queue for roles that cannot see it", async () => {
    stubApi({
      "GET /me": me("rm", ["LOAN_READ", "CONTACT_EDIT"]),
      "GET /users": USERS,
      "GET /loans": PORTFOLIO,
    });
    renderAt("/loans", "/loans", <PortfolioPage />);
    expect(await screen.findByText("6 packages ready to intake")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Open the intake queue" })).toBeNull();
  });
});
