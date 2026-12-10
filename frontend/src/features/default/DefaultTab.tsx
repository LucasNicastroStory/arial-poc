import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Loan360 } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { DefaultStatusChip, ErrorNotice, Loading, Notice } from "../../components/ui";
import { formatIsoDate } from "../../lib/format";
import { EvidenceView, NoticePreview } from "./EvidenceView";

/** Loan 360 default panel (US-19, FR-401 to FR-403): eligibility, evidence, notice, initiate. */
export function DefaultTab({ loan }: { loan: Loan360 }) {
  const { can } = useActingUser();
  const queryClient = useQueryClient();
  const [reason, setReason] = useState("");
  const preview = useQuery({
    queryKey: ["default-preview", loan.id],
    queryFn: () => api.defaultPreview(loan.id),
  });
  const initiate = useMutation({
    mutationFn: () => api.initiateDefault(loan.id, reason),
    onSuccess: () => {
      setReason("");
      void queryClient.invalidateQueries();
    },
  });
  if (preview.isPending) return <Loading what="default details" />;
  if (preview.isError) return <ErrorNotice error={preview.error} />;
  const p = preview.data;
  const live = p.cases.some((c) => c.status === "PENDING_APPROVAL" || c.status === "APPROVED");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    initiate.mutate();
  };

  return (
    <div className="default-tab">
      {p.cases.length ? (
        <section aria-labelledby="cases-title">
          <h2 id="cases-title" className="section-title">
            Default cases
          </h2>
          <ul className="case-list">
            {p.cases.map((c) => (
              <li key={c.id}>
                <DefaultStatusChip status={c.status} />{" "}
                <Link to={`/default-cases/${c.id}`}>
                  Case opened {formatIsoDate(c.initiated_on)} by {c.initiated_by_name}
                </Link>
                {c.decided_on ? (
                  <span className="sub">
                    {" "}
                    · {c.status === "WITHDRAWN" ? "withdrawn" : "decided"}{" "}
                    {formatIsoDate(c.decided_on)} by {c.decided_by_name}
                  </span>
                ) : null}
                {c.notice_sent_on ? (
                  <span className="sub">
                    {" "}
                    · notice sent {formatIsoDate(c.notice_sent_on)} ({c.notice_method})
                  </span>
                ) : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {live ? null : (
        <Notice
          tone={p.eligible ? "warn" : "info"}
          title={p.eligible ? "Eligible for default" : "Not eligible"}
        >
          {p.why}
        </Notice>
      )}

      {p.eligible || p.stage === "DEFAULT_REVIEW" ? (
        <div className="grid two">
          <section aria-labelledby="evidence-title">
            <h2 id="evidence-title" className="section-title">
              Evidence as of {formatIsoDate(p.evidence.as_of)}
            </h2>
            <EvidenceView evidence={p.evidence} label="Evidence" />
          </section>
          <section aria-labelledby="notice-title">
            <h2 id="notice-title" className="section-title">
              Notice preview
            </h2>
            <NoticePreview notice={p.notice} />
          </section>
        </div>
      ) : null}

      {p.eligible && can("DEFAULT_INITIATE") ? (
        <form className="call-form" onSubmit={submit} aria-label="Initiate default">
          <label className="field">
            Internal reason (not shown on the notice)
            <textarea
              rows={3}
              required
              minLength={3}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </label>
          <p className="sub">
            A credit officer who did not initiate the case must approve it before the notice is
            generated.
          </p>
          <ErrorNotice error={initiate.error} />
          <div className="actions">
            <button type="submit" className="button" disabled={initiate.isPending}>
              Initiate default
            </button>
          </div>
        </form>
      ) : null}
      {initiate.isSuccess ? (
        <Notice tone="ok" title="Default initiated">
          The case is waiting for a credit officer.{" "}
          <Link to={`/default-cases/${initiate.data.id}`}>Open the case</Link>
        </Notice>
      ) : null}
    </div>
  );
}
