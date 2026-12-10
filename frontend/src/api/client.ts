// Typed client for the F0 endpoints in specs/001-repo-foundation/contracts/api-f0.openapi.yaml.

export type UpDown = "up" | "down";

export interface Health {
  status: "ok" | "degraded";
  components: { database: UpDown; mail: UpDown };
  version: string;
  as_of: string;
}

export type Role = "ops_analyst" | "rm" | "collections" | "credit_officer" | "auditor";

export interface User {
  id: string;
  name: string;
  role: Role;
  email: string;
  phone: string | null;
}

export class ApiError extends Error {
  constructor(
    readonly path: string,
    readonly status: number,
  ) {
    super(`${path} returned ${status}`);
    this.name = "ApiError";
  }
}

const BASE = "/api/v1";

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { headers: { Accept: "application/json" } });
  if (!res.ok) throw new ApiError(path, res.status);
  return (await res.json()) as T;
}

export const api = {
  health: () => getJson<Health>("/health"),
  users: () => getJson<User[]>("/users"),
};
