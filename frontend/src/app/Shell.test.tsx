import { screen, within, fireEvent, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Layout } from "./Layout";
import { SystemPage } from "./SystemPage";
import { OPS_ME, USERS, me, renderAt, stubApi } from "../test-utils";
import { Route, Routes } from "react-router-dom";

const HEALTH_UP = {
  status: "ok",
  components: { database: "up", mail: "up" },
  version: "0.2.0",
  as_of: "2026-12-15",
};

function shell() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/system" element={<SystemPage />} />
      </Route>
    </Routes>
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("system page and header", () => {
  it("shows health, the as-of date and the users", async () => {
    stubApi({
      "GET /health": HEALTH_UP,
      "GET /users": USERS,
      "GET /me": OPS_ME,
      "GET /system/as-of": { as_of: "2026-12-15" },
    });
    renderAt("/system", "/*", shell());
    expect(await screen.findByText("All components up")).toBeInTheDocument();
    expect(await screen.findByTestId("as-of")).toHaveTextContent("15 Dec 2026");
    for (const name of ["Web app", "Service", "Database", "Mail catcher"]) {
      expect(within(screen.getByTestId(`health-${name}`)).getByText("Up")).toBeInTheDocument();
    }
    expect(await screen.findByRole("link", { name: "Intake queue" })).toBeInTheDocument();
  });

  it("reports a down component", async () => {
    stubApi({
      "GET /health": {
        ...HEALTH_UP,
        status: "degraded",
        components: { database: "up", mail: "down" },
      },
      "GET /users": USERS,
      "GET /me": OPS_ME,
      "GET /system/as-of": { as_of: "2026-12-15" },
    });
    renderAt("/system", "/*", shell());
    expect(await screen.findByText("Attention needed")).toBeInTheDocument();
    expect(within(screen.getByTestId("health-Mail catcher")).getByText("Down")).toBeInTheDocument();
  });

  it("switches the acting user and hides the queue from an RM", async () => {
    const calls = stubApi({
      "GET /health": HEALTH_UP,
      "GET /users": USERS,
      "GET /me": (_: unknown, init: RequestInit) =>
        (init.headers as Record<string, string>)["X-User-Id"] === "u-rm-01"
          ? me("rm", ["AS_OF_WRITE", "LOAN_READ"])
          : OPS_ME,
      "GET /system/as-of": { as_of: "2026-12-15" },
    });
    renderAt("/system", "/*", shell());
    const select = await screen.findByLabelText("Acting user");
    await screen.findByRole("link", { name: "Intake queue" });
    fireEvent.change(select, { target: { value: "u-rm-01" } });
    await waitFor(() =>
      expect(screen.queryByRole("link", { name: "Intake queue" })).not.toBeInTheDocument(),
    );
    expect(calls.some((c) => c.headers["X-User-Id"] === "u-rm-01")).toBe(true);
  });

  it("sets the shared as-of date", async () => {
    const calls = stubApi({
      "GET /health": HEALTH_UP,
      "GET /users": USERS,
      "GET /me": OPS_ME,
      "GET /system/as-of": { as_of: "2026-12-15" },
      "PUT /system/as-of": { as_of: "2027-01-12" },
    });
    renderAt("/system", "/*", shell());
    fireEvent.click(await screen.findByRole("button", { name: "Change" }));
    fireEvent.change(screen.getByLabelText("New as-of date"), { target: { value: "2027-01-12" } });
    fireEvent.click(screen.getByRole("button", { name: "Set" }));
    await waitFor(() =>
      expect(
        calls.some(
          (c) => c.method === "PUT" && (c.body as { as_of: string }).as_of === "2027-01-12",
        ),
      ).toBe(true),
    );
  });
});
