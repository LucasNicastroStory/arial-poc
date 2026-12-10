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
    default:
      return "";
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
