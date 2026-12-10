import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, downloadFile, type LoanSummary } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { ErrorNotice, Loading, Notice, StatusChip } from "../../components/ui";
import { CONTACT_LABELS, DOC_LABELS, formatIsoDate, formatMoney } from "../../lib/format";
import { AuditTimeline } from "../audit/AuditTimeline";

type Tab = "schedule" | "contacts" | "documents" | "audit";

const TERMS: [string, string, (v: string) => string][] = [
  ["principal", "Principal", formatMoney],
  ["annual_rate", "Rate", (v) => `${v}%`],
  ["rate_type", "Rate type", (v) => v],
  ["day_count", "Day count", (v) => v],
  ["stated_installment", "Installment", formatMoney],
  ["installments", "Installments", (v) => v],
  ["amort_months", "Amortization", (v) => `${v} months`],
  ["first_payment_date", "First payment", formatIsoDate],
  ["maturity_date", "Maturity", formatIsoDate],
  ["balloon", "Balloon", (v) => v],
  ["late_charge_pct", "Late charge", (v) => `${v}%`],
  ["grace_days", "Grace period", (v) => `${v} days`],
];

export function LoanSummaryPage() {
  const { id = "" } = useParams();
  const { can } = useActingUser();
  const [tab, setTab] = useState<Tab>("schedule");
  const loan = useQuery({ queryKey: ["loan", id], queryFn: () => api.loan(id) });
  if (loan.isPending) return <Loading what="the loan" />;
  if (loan.isError) return <ErrorNotice error={loan.error} />;
  const l = loan.data;
  const tabs: [Tab, string][] = [
    ["schedule", `Schedule (${l.schedule.length})`],
    ["contacts", `Contacts (${l.contacts.length})`],
    ["documents", `Documents (${l.documents.length})`],
  ];
  if (can("AUDIT_READ")) tabs.push(["audit", "Audit"]);

  return (
    <>
      <div className="page-head">
        <div>
          <p className="crumbs">
            <Link to="/loans">Loans</Link>
          </p>
          <h1 className="page-title">{l.borrower}</h1>
          <p className="lede">
            <span className="mono">Loan {l.loan_number}</span> <StatusChip status={l.status} />
          </p>
        </div>
      </div>
      {l.ledger_linked ? null : (
        <Notice tone="warn" title="No payment data">
          The servicing ledger has no record of loan {l.loan_number}. Only the contractual schedule
          is shown.
        </Notice>
      )}
      <section className="panel" aria-labelledby="terms-title">
        <div className="panel-head">
          <h2 id="terms-title">Key terms</h2>
          <p className="sub">
            {l.ledger_linked
              ? `${l.ledger_transaction_count} ledger transactions linked`
              : "Ledger not linked"}
            {" · "}journey stage and alerts are evaluated in a later release
          </p>
        </div>
        <dl className="terms">
          {TERMS.map(([key, label, fmt]) =>
            l.terms[key] ? (
              <div key={key}>
                <dt>{label}</dt>
                <dd>{fmt(l.terms[key] ?? "")}</dd>
              </div>
            ) : null,
          )}
        </dl>
      </section>

      <div className="tabs" role="tablist" aria-label="Loan details">
        {tabs.map(([key, label]) => (
          <button
            key={key}
            type="button"
            role="tab"
            id={`tab-${key}`}
            aria-selected={tab === key}
            aria-controls={`panel-${key}`}
            className={tab === key ? "active" : ""}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </div>
      <div
        role="tabpanel"
        id={`panel-${tab}`}
        aria-labelledby={`tab-${tab}`}
        className="panel flush"
      >
        {tab === "schedule" ? <Schedule loan={l} /> : null}
        {tab === "contacts" ? <Contacts loan={l} /> : null}
        {tab === "documents" ? <Documents loan={l} /> : null}
        {tab === "audit" ? <AuditTimeline loanId={l.id} loanNumber={l.loan_number} /> : null}
      </div>
    </>
  );
}

function Schedule({ loan }: { loan: LoanSummary }) {
  return (
    <div className="scroll">
      <table className="schedule">
        <thead>
          <tr>
            <th scope="col" className="num">
              #
            </th>
            <th scope="col">Due</th>
            <th scope="col" className="num">
              Payment
            </th>
            <th scope="col" className="num">
              Interest
            </th>
            <th scope="col" className="num">
              Principal
            </th>
            <th scope="col" className="num">
              Balance after
            </th>
            <th scope="col">Interest / principal</th>
          </tr>
        </thead>
        <tbody>
          {loan.schedule.map((r) => (
            <tr
              key={r.number}
              className={
                r.number === loan.schedule.length && loan.terms.balloon === "Yes" ? "balloon" : ""
              }
            >
              <td className="num">{r.number}</td>
              <td>{formatIsoDate(r.due_date)}</td>
              <td className="num">{formatMoney(r.payment)}</td>
              <td className="num">{formatMoney(r.interest)}</td>
              <td className="num">{formatMoney(r.principal)}</td>
              <td className="num">{formatMoney(r.closing_balance)}</td>
              <td>
                <span
                  className="split"
                  aria-label={`${r.interest_pct}% interest, ${r.principal_pct}% principal`}
                >
                  <span className="i" style={{ width: `${r.interest_pct}%` }} />
                </span>
                <span className="sub">
                  {" "}
                  {r.interest_pct}% / {r.principal_pct}%
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Contacts({ loan }: { loan: LoanSummary }) {
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Role</th>
          <th scope="col">Name</th>
          <th scope="col">Email</th>
          <th scope="col">Phone</th>
          <th scope="col">Address</th>
        </tr>
      </thead>
      <tbody>
        {loan.contacts.map((c) => (
          <tr key={c.id}>
            <td>{CONTACT_LABELS[c.role] ?? c.role}</td>
            <td>
              <div className="strong">{c.name ?? c.organisation ?? "—"}</div>
              {c.title || (c.name && c.organisation) ? (
                <div className="sub">
                  {[c.title, c.name ? c.organisation : null].filter(Boolean).join(", ")}
                </div>
              ) : null}
            </td>
            <td className="mono">{c.email ?? "—"}</td>
            <td>{c.phone ?? "—"}</td>
            <td>{c.address ?? "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Documents({ loan }: { loan: LoanSummary }) {
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Document</th>
          <th scope="col">Type</th>
          <th scope="col" className="num">
            Pages
          </th>
        </tr>
      </thead>
      <tbody>
        {loan.documents.map((d) => (
          <tr key={d.id}>
            <td>
              <button
                type="button"
                className="link-button"
                onClick={() => void downloadFile(`/documents/${d.id}/file`, d.filename)}
              >
                {d.filename}
              </button>
            </td>
            <td>{d.doc_type ? (DOC_LABELS[d.doc_type] ?? d.doc_type) : "—"}</td>
            <td className="num">{d.page_count}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
