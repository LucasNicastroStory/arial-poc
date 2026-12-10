import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { formatIsoDate } from "../lib/format";
import { HealthPanel } from "./HealthPanel";
import { UsersPanel } from "./UsersPanel";

export function App() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, refetchInterval: 10_000 });
  const users = useQuery({ queryKey: ["users"], queryFn: api.users });

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <span className="wordmark">ARIAL</span>
          <span className="tagline">Commercial loan workspace</span>
        </div>
        <div className="asof" aria-live="polite">
          <span className="asof-label">As of</span>
          <span className="asof-date" data-testid="as-of">
            {health.data ? formatIsoDate(health.data.as_of) : "—"}
          </span>
        </div>
      </header>
      <main className="content">
        <p className="lede">
          Demo environment. Loan intake and the loan workspace arrive in the next features; this
          page confirms everything they depend on is running.
        </p>
        <div className="grid">
          <HealthPanel
            health={health.data}
            serviceReachable={!health.isError}
            checking={health.isPending}
          />
          <UsersPanel users={users.data} failed={users.isError} />
        </div>
      </main>
      <footer className="foot">
        Synthetic data only. Email goes to the local mail catcher, never to real addresses.
        {health.data ? <span className="version">v{health.data.version}</span> : null}
      </footer>
    </div>
  );
}
