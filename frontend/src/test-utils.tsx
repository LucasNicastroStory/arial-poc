import type { ReactElement } from "react";
import { render } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { vi } from "vitest";
import { ActingUserProvider } from "./app/ActingUser";

type Handler = unknown | ((body: unknown, init: RequestInit) => unknown);
export type Routes_ = Record<string, Handler>; // "GET /intake-queue": response

export const USERS = [
  {
    id: "u-ops-01",
    name: "Marcus Oyelaran",
    role: "ops_analyst",
    email: "m@demobank.example",
    phone: null,
  },
  { id: "u-rm-01", name: "Dana Whitfield", role: "rm", email: "d@demobank.example", phone: null },
  {
    id: "u-aud-01",
    name: "Samuel Achterberg",
    role: "auditor",
    email: "s@demobank.example",
    phone: null,
  },
];

export function me(role: string, actions: string[]) {
  return { id: "u-x", name: "X", role, email: "x@demobank.example", actions, demo_mode: true };
}

export const OPS_ME = me("ops_analyst", [
  "AS_OF_WRITE",
  "INTAKE_READ",
  "INTAKE_WRITE",
  "LOAN_READ",
]);

/** Stub fetch with "METHOD /path" keys. Numbers are error statuses. Records calls. */
export function stubApi(routes: Routes_) {
  const calls: { method: string; path: string; body: unknown; headers: Record<string, string> }[] =
    [];
  const fetchMock = vi.fn(async (url: string, init: RequestInit = {}) => {
    const method = (init.method ?? "GET").toUpperCase();
    const path = url.replace("/api/v1", "");
    const body = typeof init.body === "string" ? (JSON.parse(init.body) as unknown) : init.body;
    calls.push({ method, path, body, headers: (init.headers ?? {}) as Record<string, string> });
    const key = `${method} ${path}`;
    if (!(key in routes))
      return new Response(JSON.stringify({ title: `no stub for ${key}` }), { status: 404 });
    let value = routes[key];
    if (typeof value === "function")
      value = (value as (b: unknown, i: RequestInit) => unknown)(body, init);
    if (typeof value === "number") {
      return new Response(JSON.stringify({ title: "Error", detail: `failed with ${value}` }), {
        status: value,
      });
    }
    if (value instanceof Blob)
      return new Response("png-bytes", { status: 200, headers: { "Content-Type": "image/png" } });
    return new Response(JSON.stringify(value), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  vi.stubGlobal(
    "URL",
    Object.assign(URL, { createObjectURL: () => "blob:page", revokeObjectURL: () => undefined }),
  );
  return calls;
}

export function renderAt(path: string, routePath: string, element: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <ActingUserProvider>
          <Routes>
            <Route path={routePath} element={element} />
            <Route path="*" element={<p>navigated</p>} />
          </Routes>
        </ActingUserProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
