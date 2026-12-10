import { render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import type { Health, User } from "../api/client";

const USERS: User[] = [
  {
    id: "u-aud-01",
    name: "Grace Liu",
    role: "auditor",
    email: "grace.liu@demobank.example",
    phone: null,
  },
  {
    id: "u-ops-01",
    name: "Marcus Oyelaran",
    role: "ops_analyst",
    email: "marcus.oyelaran@demobank.example",
    phone: null,
  },
];

function health(database: "up" | "down", mail: "up" | "down"): Health {
  return {
    status: database === "up" && mail === "up" ? "ok" : "degraded",
    components: { database, mail },
    version: "0.1.0",
    as_of: "2026-12-15",
  };
}

function stubApi(routes: Record<string, unknown | number>) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      const key = url.replace("/api/v1", "");
      const value = routes[key];
      if (typeof value === "number") return new Response("{}", { status: value });
      return new Response(JSON.stringify(value), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }),
  );
}

function renderApp() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <App />
    </QueryClientProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("shell page", () => {
  it("shows every component up, the as-of date and the seed users", async () => {
    stubApi({ "/health": health("up", "up"), "/users": USERS });
    renderApp();
    expect(await screen.findByText("All components up")).toBeInTheDocument();
    expect(screen.getByTestId("as-of")).toHaveTextContent("15 Dec 2026");
    for (const name of ["Web app", "Service", "Database", "Mail catcher"]) {
      expect(within(screen.getByTestId(`health-${name}`)).getByText("Up")).toBeInTheDocument();
    }
    expect(await screen.findByText("Marcus Oyelaran")).toBeInTheDocument();
    expect(screen.getByText("Operations analyst")).toBeInTheDocument();
    expect(screen.getByText("2 loaded")).toBeInTheDocument();
  });

  it("reports a down component without hiding the others", async () => {
    stubApi({ "/health": health("up", "down"), "/users": USERS });
    renderApp();
    expect(await screen.findByText("Attention needed")).toBeInTheDocument();
    expect(within(screen.getByTestId("health-Mail catcher")).getByText("Down")).toBeInTheDocument();
    expect(within(screen.getByTestId("health-Database")).getByText("Up")).toBeInTheDocument();
  });

  it("marks the service down when the API cannot be reached", async () => {
    stubApi({ "/health": 502, "/users": 502 });
    renderApp();
    expect(await screen.findByText("Attention needed")).toBeInTheDocument();
    expect(within(screen.getByTestId("health-Service")).getByText("Down")).toBeInTheDocument();
    expect(within(screen.getByTestId("health-Database")).getByText("Unknown")).toBeInTheDocument();
    expect(await screen.findByText(/Users could not be loaded/)).toBeInTheDocument();
  });
});
