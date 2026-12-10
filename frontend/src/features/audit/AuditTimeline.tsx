import { useQuery } from "@tanstack/react-query";
import { api, downloadFile, type AuditEvent } from "../../api/client";
import { ErrorNotice, Loading } from "../../components/ui";
import { formatDateTime } from "../../lib/format";

const ACTION_TEXT: Record<string, string> = {
  INTAKE_STARTED: "Intake started",
  INTAKE_CREATED: "Intake created",
  DOCUMENT_UPLOADED: "Document uploaded",
  INTAKE_SUBMITTED: "Submitted",
  DOCUMENT_CLASSIFIED: "Document classified",
  DOCUMENT_FAILED: "Document failed",
  INTAKE_INCOMPLETE: "Package incomplete",
  LATE_FILES_ADDED: "Late files added",
  FIELDS_EXTRACTED: "Fields extracted",
  CHECKS_RUN: "Checks run",
  FLAG_RESOLVED: "Flag resolved",
  FIELD_CORRECTED: "Field corrected",
  DOCUMENT_TYPE_CONFIRMED: "Document type confirmed",
  LOAN_ACTIVATED: "Loan activated",
  INTAKE_DECLINED: "Intake declined",
  INTAKE_RETRIED: "Retried",
  AS_OF_CHANGED: "As-of date changed",
  BRIEF_GENERATED: "Loan brief generated",
  CONTACT_ADDED: "Contact added",
  CONTACT_UPDATED: "Contact updated",
  COMMUNICATION_SEEDED: "Communication loaded",
  ALERT_OPENED: "Alert opened",
  ALERT_REOPENED: "Alert reopened",
  ALERT_RESOLVED: "Alert resolved",
  ALERT_SUPERSEDED: "Alert superseded",
  ALERT_ACTIONED: "Alert actioned",
  ALERT_SNOOZED: "Alert snoozed",
  ALERT_SNOOZE_ENDED: "Snooze ended",
  ALERT_DISMISSED: "Alert dismissed",
  OUTREACH_DRAFTED: "Outreach drafted",
  OUTREACH_VALUE_CONFIRMED: "Value confirmed",
  OUTREACH_SENT: "Email sent",
  CALL_LOGGED: "Call logged",
  DEFAULT_CASE_SEEDED: "Default case loaded",
  DEFAULT_INITIATED: "Default initiated",
  DEFAULT_APPROVED: "Default approved",
  DEFAULT_REJECTED: "Default rejected",
  DEFAULT_WITHDRAWN: "Default withdrawn",
  NOTICE_MARKED_SENT: "Notice marked sent",
};

function detail(e: AuditEvent): string {
  const a = (e.after ?? {}) as Record<string, unknown>;
  switch (e.action) {
    case "DOCUMENT_UPLOADED":
    case "FIELDS_EXTRACTED":
      return String(a.filename ?? "");
    case "DOCUMENT_CLASSIFIED":
      return `${String(a.filename ?? "")}: ${String(a.doc_type ?? "")} (${String(a.confidence ?? "")})`;
    case "FLAG_RESOLVED":
      return `${String(a.code ?? "")} ${String(a.resolution ?? "").toLowerCase()}${a.reason ? `: “${String(a.reason)}”` : ""}`;
    case "FIELD_CORRECTED": {
      const b = (e.before ?? {}) as Record<string, unknown>;
      return `${String(a.key ?? "")}: ${String(b.value ?? "")} → ${String(a.value ?? "")}`;
    }
    case "INTAKE_INCOMPLETE":
      return ((a.missing as { reason: string }[] | undefined) ?? []).map((m) => m.reason).join(" ");
    case "CHECKS_RUN":
      return `${((a.open_flags as string[] | undefined) ?? []).length} flags raised`;
    case "LOAN_ACTIVATED":
      return `Loan ${String(a.loan_number ?? "")}`;
    case "DEFAULT_INITIATED":
    case "DEFAULT_APPROVED":
    case "DEFAULT_REJECTED":
    case "DEFAULT_WITHDRAWN":
      return a.reason ? `“${String(a.reason)}”` : "";
    case "NOTICE_MARKED_SENT":
      return `${String(a.method ?? "")}, ${String(a.sent_on ?? "")}`;
    default:
      return e.action.startsWith("ALERT_") && a.rule ? String(a.rule) : "";
  }
}

export function AuditTimeline({ loanId, loanNumber }: { loanId: string; loanNumber: string }) {
  const events = useQuery({ queryKey: ["audit", loanId], queryFn: () => api.audit(loanId) });
  if (events.isPending) return <Loading what="the audit history" />;
  if (events.isError) return <ErrorNotice error={events.error} />;
  return (
    <div>
      <div className="panel-head padded">
        <p className="sub">{events.data.length} events, oldest first. The log is append-only.</p>
        <button
          type="button"
          className="secondary small"
          onClick={() =>
            void downloadFile(`/loans/${loanId}/audit/export`, `audit-${loanNumber}.json`)
          }
        >
          Export JSON
        </button>
      </div>
      <table className="audit">
        <thead>
          <tr>
            <th scope="col">When</th>
            <th scope="col">Actor</th>
            <th scope="col">Action</th>
            <th scope="col">Detail</th>
          </tr>
        </thead>
        <tbody>
          {events.data.map((e) => (
            <tr key={e.id}>
              <td className="nowrap">{formatDateTime(e.occurred_at)}</td>
              <td>
                <span className="strong">{e.actor_id}</span>
                {e.actor_type === "AGENT" ? (
                  <div className="sub">
                    {e.prompt_version} · {e.model_id}
                  </div>
                ) : null}
              </td>
              <td>{ACTION_TEXT[e.action] ?? e.action}</td>
              <td className="detail">{detail(e)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
