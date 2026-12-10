import { useCallback, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, downloadFile, type Loan360 } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { ErrorNotice, Loading, Notice, StageChip } from "../../components/ui";
import { DOC_LABELS, formatIsoDate } from "../../lib/format";
import { AuditTimeline } from "../audit/AuditTimeline";
import { DefaultTab } from "../default/DefaultTab";
import { ContactsTab } from "./ContactsTab";
import { Overview } from "./Overview";
import { PaymentsTab } from "./PaymentsTab";
import { ScheduleTab } from "./ScheduleTab";
import { SourceDrawer, type SourceView } from "./SourceDrawer";
import { TimelineTab } from "./TimelineTab";

type Tab =
  | "overview"
  | "schedule"
  | "payments"
  | "timeline"
  | "contacts"
  | "documents"
  | "default"
  | "audit";

const DEFAULT_STAGES = ["DEFAULT_REVIEW", "DEFAULT_PENDING_APPROVAL", "IN_DEFAULT"];

/** Loan 360 (US-07 to US-12, FR-202 to FR-212). */
export function Loan360Page() {
  const { id = "" } = useParams();
  const { can } = useActingUser();
  const [tab, setTab] = useState<Tab>("overview");
  const [source, setSource] = useState<SourceView | null>(null);
  const close = useCallback(() => setSource(null), []);
  const loan = useQuery({ queryKey: ["loan", id], queryFn: () => api.loan(id) });
  if (loan.isPending) return <Loading what="the loan" />;
  if (loan.isError) return <ErrorNotice error={loan.error} />;
  const l = loan.data;
  const tabs: [Tab, string][] = [
    ["overview", "Overview"],
    ["schedule", "Schedule"],
    ["payments", "Payments"],
    ["timeline", "Timeline"],
    ["contacts", "Contacts"],
    ["documents", `Documents (${l.documents.length})`],
  ];
  if (DEFAULT_STAGES.includes(l.stage)) tabs.push(["default", "Default"]);
  if (can("AUDIT_READ")) tabs.push(["audit", "Audit"]);

  return (
    <>
      <div className="page-head">
        <div>
          <p className="crumbs">
            <Link to="/loans">Portfolio</Link>
          </p>
          <h1 className="page-title">{l.borrower}</h1>
          <p className="lede loan-header">
            <span className="mono">Loan {l.loan_number}</span>
            <StageChip stage={l.stage} />
            <span>
              <strong>{l.dpd}</strong> DPD
            </span>
            <span>RM {l.rm?.name ?? "—"}</span>
            <span>As of {formatIsoDate(l.as_of)}</span>
          </p>
        </div>
      </div>
      {l.ledger_found ? null : (
        <Notice tone="warn" title="No payment data">
          The servicing ledger has no record of loan {l.loan_number}. Every installment due is shown
          as unpaid until payment data is available.
        </Notice>
      )}
      {l.data_issues.length ? (
        <Notice tone="warn" title="Ledger data issues">
          <ul>
            {l.data_issues.map((i) => (
              <li key={i.transaction_id + i.message}>
                {i.transaction_id}: {i.message}
              </li>
            ))}
          </ul>
        </Notice>
      ) : null}

      <div className="tabs" role="tablist" aria-label="Loan details">
        {tabs.map(([key, label]) => (
          <button
            key={key}
            type="button"
            role="tab"
            id={`tab-${key}`}
            aria-selected={tab === key}
            aria-controls={`tabpanel-${key}`}
            className={tab === key ? "active" : ""}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </div>
      <div
        role="tabpanel"
        id={`tabpanel-${tab}`}
        aria-labelledby={`tab-${tab}`}
        className={tab === "overview" || tab === "default" ? "tab-body" : "panel flush"}
      >
        {tab === "overview" ? <Overview loan={l} onSource={setSource} /> : null}
        {tab === "schedule" ? <ScheduleTab loan={l} /> : null}
        {tab === "payments" ? <PaymentsTab loan={l} /> : null}
        {tab === "timeline" ? <TimelineTab loan={l} /> : null}
        {tab === "contacts" ? <ContactsTab loan={l} onSource={setSource} /> : null}
        {tab === "documents" ? <Documents loan={l} onSource={setSource} /> : null}
        {tab === "default" ? <DefaultTab loan={l} /> : null}
        {tab === "audit" ? <AuditTimeline loanId={l.id} loanNumber={l.loan_number} /> : null}
      </div>
      {source ? <SourceDrawer view={source} onClose={close} /> : null}
    </>
  );
}

function Documents({ loan, onSource }: { loan: Loan360; onSource: (v: SourceView) => void }) {
  return (
    <table>
      <caption className="sr-only">Loan documents</caption>
      <thead>
        <tr>
          <th scope="col">Document</th>
          <th scope="col">Type</th>
          <th scope="col" className="num">
            Pages
          </th>
          <th scope="col">
            <span className="sr-only">Actions</span>
          </th>
        </tr>
      </thead>
      <tbody>
        {loan.documents.map((d) => (
          <tr key={d.id}>
            <td>{d.filename}</td>
            <td>{d.doc_type ? (DOC_LABELS[d.doc_type] ?? d.doc_type) : "—"}</td>
            <td className="num">{d.page_count}</td>
            <td className="action">
              <button
                type="button"
                className="link-button"
                onClick={() =>
                  onSource({ title: d.filename, documentId: d.id, filename: d.filename, page: 1 })
                }
              >
                View
              </button>{" "}
              <button
                type="button"
                className="link-button"
                onClick={() => void downloadFile(`/documents/${d.id}/file`, d.filename)}
              >
                Download
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
