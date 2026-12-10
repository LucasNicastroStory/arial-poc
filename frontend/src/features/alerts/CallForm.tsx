import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Alert, type CallIn } from "../../api/client";
import { ErrorNotice, Notice } from "../../components/ui";
import { CONTACT_LABELS, OUTCOME_LABELS } from "../../lib/format";

/** Log a call and any promise to pay (US-17, FR-309). */
export function CallForm({
  loanId,
  alert,
  onDone,
}: {
  loanId: string;
  alert: Alert | null;
  onDone: () => void;
}) {
  const queryClient = useQueryClient();
  const contacts = useQuery({
    queryKey: ["contacts", loanId],
    queryFn: () => api.contacts(loanId),
  });
  const [contactId, setContactId] = useState("");
  const [outcome, setOutcome] = useState<CallIn["outcome"]>("REACHED");
  const [notes, setNotes] = useState("");
  const [promiseDate, setPromiseDate] = useState("");
  const [promiseAmount, setPromiseAmount] = useState("");
  const log = useMutation({
    mutationFn: () =>
      api.logCall(loanId, {
        outcome,
        notes,
        contact_id: contactId || null,
        alert_id: alert?.id ?? null,
        promise_date: outcome === "PROMISE_TO_PAY" ? promiseDate || null : null,
        promise_amount: outcome === "PROMISE_TO_PAY" ? promiseAmount || null : null,
      }),
    onSuccess: () => void queryClient.invalidateQueries(),
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    log.mutate();
  };
  if (log.isSuccess) {
    return (
      <Notice tone="ok" title="Call logged">
        It is on the loan&apos;s timeline.
        <div className="actions">
          <button type="button" className="button small" onClick={onDone}>
            Done
          </button>
        </div>
      </Notice>
    );
  }
  return (
    <form className="call-form" onSubmit={submit} aria-label="Log a call">
      {alert ? (
        <p className="sub">
          {alert.rule} {alert.name}: {alert.reason}
        </p>
      ) : null}
      <label className="field">
        Contact
        <select value={contactId} onChange={(e) => setContactId(e.target.value)}>
          <option value="">Not recorded</option>
          {(contacts.data ?? []).map((c) => (
            <option key={c.id} value={c.id}>
              {c.name ?? c.organisation} ({CONTACT_LABELS[c.role] ?? c.role})
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Outcome
        <select value={outcome} onChange={(e) => setOutcome(e.target.value as CallIn["outcome"])}>
          {Object.entries(OUTCOME_LABELS).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
      </label>
      {outcome === "PROMISE_TO_PAY" ? (
        <div className="form-grid">
          <label className="field">
            Promised date
            <input
              type="date"
              required
              value={promiseDate}
              onChange={(e) => setPromiseDate(e.target.value)}
            />
          </label>
          <label className="field">
            Promised amount
            <input
              inputMode="decimal"
              required
              value={promiseAmount}
              onChange={(e) => setPromiseAmount(e.target.value)}
            />
          </label>
        </div>
      ) : null}
      <label className="field">
        Notes
        <textarea rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      {alert && (outcome === "REACHED" || outcome === "PROMISE_TO_PAY" || outcome === "DISPUTE") ? (
        <p className="sub">Logging this call marks the alert as actioned.</p>
      ) : null}
      <ErrorNotice error={log.error} />
      <div className="actions">
        <button type="submit" className="button" disabled={log.isPending}>
          Log call
        </button>
      </div>
    </form>
  );
}
