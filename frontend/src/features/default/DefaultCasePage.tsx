import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, downloadFile, type DefaultCase } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { DefaultStatusChip, ErrorNotice, Loading, Notice, StageChip } from "../../components/ui";
import { NOTICE_METHODS, formatIsoDate, formatMoney } from "../../lib/format";
import { EvidenceView, NoticePreview } from "./EvidenceView";

/** One default case: evidence, notice, and the maker-checker actions (US-20, BR-402, BR-403). */
export function DefaultCasePage() {
  const { id = "" } = useParams();
  const { me, can } = useActingUser();
  const query = useQuery({ queryKey: ["default-case", id], queryFn: () => api.defaultCase(id) });
  if (query.isPending) return <Loading what="the default case" />;
  if (query.isError) return <ErrorNotice error={query.error} />;
  const c = query.data;
  const pending = c.status === "PENDING_APPROVAL";
  const mine = me?.id === c.initiated_by;
  const canDecide = pending && can("DEFAULT_DECIDE") && !mine;
  const canWithdraw = pending && can("DEFAULT_INITIATE") && mine;
  const canMarkSent = c.status === "APPROVED" && !c.notice_sent_on && can("DEFAULT_INITIATE");
  const noticeName = `Notice_of_Default_${c.loan_number}_${c.decided_on ?? ""}.pdf`;

  return (
    <>
      <div className="page-head">
        <div>
          <p className="crumbs">
            <Link to={`/loans/${c.loan_id}`}>
              {c.borrower} · Loan {c.loan_number}
            </Link>
          </p>
          <h1 className="page-title">Default case</h1>
          <p className="lede loan-header">
            <DefaultStatusChip status={c.status} />
            <StageChip stage={c.stage} />
            <span>
              Opened {formatIsoDate(c.initiated_on)} by {c.initiated_by_name}
            </span>
            {c.decided_on ? (
              <span>
                {c.status === "WITHDRAWN" ? "Withdrawn" : "Decided"} {formatIsoDate(c.decided_on)}{" "}
                by {c.decided_by_name}
              </span>
            ) : null}
          </p>
        </div>
      </div>

      <section className="panel" aria-labelledby="reason-title">
        <div className="panel-head">
          <h2 id="reason-title">Reasons</h2>
        </div>
        <dl className="figures compact reasons">
          <div>
            <dt>Initiator&apos;s reason</dt>
            <dd>{c.reason}</dd>
          </div>
          {c.decision_reason ? (
            <div>
              <dt>{c.status === "WITHDRAWN" ? "Withdrawal reason" : "Decision note"}</dt>
              <dd>{c.decision_reason}</dd>
            </div>
          ) : null}
          {c.notice_sent_on ? (
            <div>
              <dt>Notice sent</dt>
              <dd>
                {formatIsoDate(c.notice_sent_on)} by {c.notice_method}
              </dd>
            </div>
          ) : null}
        </dl>
      </section>

      {canDecide ? <DecisionForm c={c} /> : null}
      {pending && can("DEFAULT_DECIDE") && mine ? (
        <Notice tone="info" title="You initiated this case">
          A different credit officer must decide it.
        </Notice>
      ) : null}
      {canWithdraw ? <WithdrawForm c={c} /> : null}
      {canMarkSent ? <NoticeSentForm c={c} /> : null}

      <div className="grid two">
        <section className="panel" aria-labelledby="now-title">
          <div className="panel-head">
            <h2 id="now-title">
              {c.status === "APPROVED"
                ? `Evidence on approval, ${formatIsoDate(c.evidence_now.as_of)}`
                : `Evidence now, ${formatIsoDate(c.evidence_now.as_of)}`}
            </h2>
          </div>
          <EvidenceView evidence={c.evidence_now} label="Current evidence" />
          {c.evidence_at_initiation && c.evidence_at_initiation.total !== c.evidence_now.total ? (
            <p className="sub">
              At initiation on {formatIsoDate(c.evidence_at_initiation.as_of)} the total past due
              was {formatMoney(c.evidence_at_initiation.total)} at {c.evidence_at_initiation.dpd}{" "}
              days past due.
            </p>
          ) : null}
        </section>
        <section className="panel" aria-labelledby="notice-title">
          <div className="panel-head">
            <h2 id="notice-title">{c.notice.draft ? "Notice preview" : "Notice of default"}</h2>
            {c.notice_document_id ? (
              <button
                type="button"
                className="button secondary small"
                onClick={() =>
                  void downloadFile(`/documents/${c.notice_document_id}/file`, noticeName)
                }
              >
                Download PDF
              </button>
            ) : null}
          </div>
          <NoticePreview notice={c.notice} />
        </section>
      </div>
    </>
  );
}

function useCaseMutation<T>(fn: (v: T) => Promise<DefaultCase>) {
  const queryClient = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => void queryClient.invalidateQueries() });
}

function DecisionForm({ c }: { c: DefaultCase }) {
  const [note, setNote] = useState("");
  const decide = useCaseMutation((d: "APPROVE" | "REJECT") => api.decideDefault(c.id, d, note));
  return (
    <section className="panel padded" aria-labelledby="decide-title">
      <h2 id="decide-title" className="section-title">
        Your decision
      </h2>
      <p className="sub">
        Approving puts the loan in default and generates the notice, dated today and signed by you.
        A note is required to reject.
      </p>
      <label className="field">
        Note
        <textarea rows={2} value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
      <ErrorNotice error={decide.error} />
      <div className="actions">
        <button
          type="button"
          className="button"
          disabled={decide.isPending}
          onClick={() => decide.mutate("APPROVE")}
        >
          Approve default
        </button>
        <button
          type="button"
          className="button secondary"
          disabled={decide.isPending || note.trim().length < 3}
          onClick={() => decide.mutate("REJECT")}
        >
          Reject
        </button>
      </div>
    </section>
  );
}

function WithdrawForm({ c }: { c: DefaultCase }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const withdraw = useCaseMutation(() => api.withdrawDefault(c.id, reason));
  const submit = (e: FormEvent) => {
    e.preventDefault();
    withdraw.mutate(undefined);
  };
  if (!open) {
    return (
      <div className="actions">
        <button type="button" className="button secondary" onClick={() => setOpen(true)}>
          Withdraw case
        </button>
      </div>
    );
  }
  return (
    <form className="panel padded" onSubmit={submit} aria-label="Withdraw default case">
      <label className="field">
        Reason for withdrawing
        <textarea
          rows={2}
          required
          minLength={3}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </label>
      <ErrorNotice error={withdraw.error} />
      <div className="actions">
        <button type="submit" className="button" disabled={withdraw.isPending}>
          Withdraw
        </button>
        <button type="button" className="button secondary" onClick={() => setOpen(false)}>
          Cancel
        </button>
      </div>
    </form>
  );
}

function NoticeSentForm({ c }: { c: DefaultCase }) {
  const asOf = useQuery({ queryKey: ["as-of"], queryFn: api.asOf });
  const [method, setMethod] = useState<string>(NOTICE_METHODS[0]);
  const [picked, setSentOn] = useState("");
  const sentOn = picked || asOf.data?.as_of || "";
  const mark = useCaseMutation(() => api.noticeSent(c.id, method, sentOn));
  const submit = (e: FormEvent) => {
    e.preventDefault();
    mark.mutate(undefined);
  };
  return (
    <form className="panel padded" onSubmit={submit} aria-label="Mark notice sent">
      <h2 className="section-title">Mark the notice as sent</h2>
      <div className="form-grid">
        <label className="field">
          Method
          <select value={method} onChange={(e) => setMethod(e.target.value)}>
            {NOTICE_METHODS.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Date sent
          <input type="date" required value={sentOn} onChange={(e) => setSentOn(e.target.value)} />
        </label>
      </div>
      <ErrorNotice error={mark.error} />
      <div className="actions">
        <button type="submit" className="button" disabled={mark.isPending}>
          Mark notice sent
        </button>
      </div>
    </form>
  );
}
