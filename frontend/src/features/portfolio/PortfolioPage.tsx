import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, type PortfolioRow } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { AsOfNote, ErrorNotice, Loading, Notice, StageChip } from "../../components/ui";
import { STAGE_LABELS, STAGE_ORDER, formatIsoDate, formatMoney } from "../../lib/format";

type SortKey =
  "borrower" | "loan_number" | "outstanding" | "stage" | "dpd" | "open_alerts" | "next_due" | "rm";

const COLUMNS: { key: SortKey; label: string; numeric?: boolean }[] = [
  { key: "borrower", label: "Borrower" },
  { key: "loan_number", label: "Loan no." },
  { key: "outstanding", label: "Outstanding principal", numeric: true },
  { key: "stage", label: "Journey stage" },
  { key: "dpd", label: "DPD", numeric: true },
  { key: "open_alerts", label: "Open alerts", numeric: true },
  { key: "next_due", label: "Next due" },
  { key: "rm", label: "RM" },
];

/** Decimal strings compare by length then text, so money is never turned into a float. */
function compareMoney(a: string, b: string): number {
  const [ai = "", af = ""] = a.split(".");
  const [bi = "", bf = ""] = b.split(".");
  return ai.length - bi.length || ai.localeCompare(bi) || af.localeCompare(bf);
}

function compare(a: PortfolioRow, b: PortfolioRow, key: SortKey): number {
  switch (key) {
    case "borrower":
      return a.borrower.localeCompare(b.borrower);
    case "loan_number":
      return a.loan_number.localeCompare(b.loan_number);
    case "outstanding":
      return compareMoney(a.outstanding_principal, b.outstanding_principal);
    case "stage":
      return STAGE_ORDER.indexOf(a.stage) - STAGE_ORDER.indexOf(b.stage);
    case "dpd":
      return a.dpd - b.dpd;
    case "open_alerts":
      return a.open_alerts - b.open_alerts;
    case "next_due":
      return (a.next_due_date ?? "9999").localeCompare(b.next_due_date ?? "9999");
    case "rm":
      return (a.rm?.name ?? "").localeCompare(b.rm?.name ?? "");
  }
}

/** Portfolio (US-06, FR-201): every active loan with its stage, DPD and alerts. */
export function PortfolioPage() {
  const { can } = useActingUser();
  const portfolio = useQuery({ queryKey: ["portfolio"], queryFn: api.portfolio });
  const [stage, setStage] = useState("");
  const [rm, setRm] = useState("");
  const [alertsOnly, setAlertsOnly] = useState(false);
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({
    key: "stage",
    desc: false,
  });

  const rows = useMemo(() => {
    const all = portfolio.data?.rows ?? [];
    return all
      .filter((r) => !stage || r.stage === stage)
      .filter((r) => !rm || r.rm?.id === rm)
      .filter((r) => !alertsOnly || r.open_alerts > 0)
      .sort((a, b) => compare(a, b, sort.key) * (sort.desc ? -1 : 1));
  }, [portfolio.data, stage, rm, alertsOnly, sort]);

  if (portfolio.isPending) return <Loading what="the portfolio" />;
  if (portfolio.isError) return <ErrorNotice error={portfolio.error} />;
  const data = portfolio.data;
  const rms = [
    ...new Map(data.rows.flatMap((r) => (r.rm ? [[r.rm.id, r.rm] as const] : []))).values(),
  ];
  const total = data.rows.length;

  const sortBy = (key: SortKey) =>
    setSort((s) => (s.key === key ? { key, desc: !s.desc } : { key, desc: key === "dpd" }));

  return (
    <>
      <div className="page-head">
        <div>
          <h1 className="page-title">Portfolio</h1>
          <p className="lede">
            {total} active loans
            {rows.length !== total ? `, ${rows.length} shown` : ""}
          </p>
          <AsOfNote asOf={data.as_of} />
        </div>
      </div>
      {data.queue_waiting > 0 ? (
        <Notice tone="info" title={`${data.queue_waiting} packages ready to intake`}>
          {can("INTAKE_READ") ? (
            <Link to="/intake">Open the intake queue</Link>
          ) : (
            "The operations team will activate them."
          )}
        </Notice>
      ) : null}

      <div className="filters" role="group" aria-label="Filter loans">
        <label>
          Journey stage
          <select value={stage} onChange={(e) => setStage(e.target.value)}>
            <option value="">All stages</option>
            {STAGE_ORDER.map((s) => (
              <option key={s} value={s}>
                {STAGE_LABELS[s]}
              </option>
            ))}
          </select>
        </label>
        <label>
          RM
          <select value={rm} onChange={(e) => setRm(e.target.value)}>
            <option value="">All RMs</option>
            {rms.map((u) => (
              <option key={u.id} value={u.id}>
                {u.name}
              </option>
            ))}
          </select>
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={alertsOnly}
            onChange={(e) => setAlertsOnly(e.target.checked)}
          />
          Has open alerts
        </label>
      </div>

      <div className="panel flush">
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Loans (scrollable)">
          <table className="portfolio">
            <thead>
              <tr>
                {COLUMNS.map((c) => (
                  <th
                    key={c.key}
                    scope="col"
                    className={c.numeric ? "num" : undefined}
                    aria-sort={
                      sort.key === c.key ? (sort.desc ? "descending" : "ascending") : "none"
                    }
                  >
                    <button type="button" className="sort" onClick={() => sortBy(c.key)}>
                      {c.label}
                      <span aria-hidden="true" className="sort-mark">
                        {sort.key === c.key ? (sort.desc ? " ▼" : " ▲") : ""}
                      </span>
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>
                    <Link to={`/loans/${r.id}`}>{r.borrower}</Link>
                  </td>
                  <td className="mono">{r.loan_number}</td>
                  <td className="num">{formatMoney(r.outstanding_principal)}</td>
                  <td>
                    <StageChip stage={r.stage} />
                  </td>
                  <td className="num">{r.dpd}</td>
                  <td className="num">{r.open_alerts}</td>
                  <td className="nowrap">{formatIsoDate(r.next_due_date)}</td>
                  <td>{r.rm?.name ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length === 0 ? <p className="empty">No loans match these filters.</p> : null}
        </div>
      </div>
    </>
  );
}
