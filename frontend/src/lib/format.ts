const DATE = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

/** "2026-12-15" -> "15 Dec 2026". The as-of date is a calendar date, so it is read as UTC. */
export function formatIsoDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  if (!y || !m || !d) return iso;
  return DATE.format(new Date(Date.UTC(y, m - 1, d)));
}

export const ROLE_LABELS: Record<string, string> = {
  ops_analyst: "Operations analyst",
  rm: "Relationship manager",
  collections: "Collections",
  credit_officer: "Credit officer",
  auditor: "Auditor",
};
