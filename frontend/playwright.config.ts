import { defineConfig, devices } from "@playwright/test";

// Runs against the Compose stack started by `make demo` (or the e2e workflow).
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  // The demo data changes as tests run; keep them in one worker, in file order, on a fresh reset.
  workers: 1,
  fullyParallel: false,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:8080",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
