import type { Health } from "../api/client";

type State = "up" | "down" | "unknown" | "checking";

interface Row {
  name: string;
  detail: string;
  state: State;
}

const LABEL: Record<State, string> = {
  up: "Up",
  down: "Down",
  unknown: "Unknown",
  checking: "Checking",
};

export function healthRows(
  health: Health | undefined,
  serviceReachable: boolean,
  checking: boolean,
): Row[] {
  if (checking) {
    return [
      { name: "Web app", detail: "This page", state: "up" },
      { name: "Service", detail: "ARIAL API", state: "checking" },
      { name: "Database", detail: "PostgreSQL", state: "checking" },
      { name: "Mail catcher", detail: "Mailpit (local only)", state: "checking" },
    ];
  }
  return [
    { name: "Web app", detail: "This page", state: "up" },
    { name: "Service", detail: "ARIAL API", state: serviceReachable ? "up" : "down" },
    {
      name: "Database",
      detail: "PostgreSQL",
      state: health ? health.components.database : "unknown",
    },
    {
      name: "Mail catcher",
      detail: "Mailpit (local only)",
      state: health ? health.components.mail : "unknown",
    },
  ];
}

export function HealthPanel({
  health,
  serviceReachable,
  checking,
}: {
  health: Health | undefined;
  serviceReachable: boolean;
  checking: boolean;
}) {
  const rows = healthRows(health, serviceReachable, checking);
  const allUp = rows.every((r) => r.state === "up");
  return (
    <section className="panel" aria-labelledby="health-title">
      <div className="panel-head">
        <h2 id="health-title">System health</h2>
        <p className={`summary ${checking ? "muted" : allUp ? "ok" : "warn"}`} role="status">
          {checking ? "Checking" : allUp ? "All components up" : "Attention needed"}
        </p>
      </div>
      <ul className="health-list">
        {rows.map((r) => (
          <li key={r.name} data-testid={`health-${r.name}`}>
            <span className={`dot ${r.state}`} aria-hidden="true" />
            <span className="health-name">{r.name}</span>
            <span className="health-detail">{r.detail}</span>
            <span className={`health-state ${r.state}`}>{LABEL[r.state]}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
