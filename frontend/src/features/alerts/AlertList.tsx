import { useCallback, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, type Alert } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { Drawer } from "../../components/Drawer";
import { AlertStatusChip, ErrorNotice, SeverityChip, StageChip } from "../../components/ui";
import { formatIsoDate } from "../../lib/format";
import { CallForm } from "./CallForm";
import { OutreachComposer } from "./OutreachComposer";

type Panel = { kind: "email" | "call"; alert: Alert } | null;

/** Alerts with why they fired and what to do; actions for the roles allowed (US-15 to US-18). */
export function AlertList({
  alerts,
  showLoan,
  empty,
}: {
  alerts: Alert[];
  showLoan?: boolean;
  empty: string;
}) {
  const [panel, setPanel] = useState<Panel>(null);
  const close = useCallback(() => setPanel(null), []);
  return (
    <>
      {alerts.length === 0 ? (
        empty ? (
          <p className="empty">{empty}</p>
        ) : null
      ) : (
        <ul className="alert-list">
          {alerts.map((a) => (
            <AlertItem key={a.id} alert={a} showLoan={showLoan} onPanel={setPanel} />
          ))}
        </ul>
      )}
      {panel ? (
        <Drawer
          title={`${panel.kind === "email" ? "Reach out" : "Log a call"}: ${panel.alert.borrower}`}
          onClose={close}
        >
          {panel.kind === "email" ? (
            <OutreachComposer loanId={panel.alert.loan_id} alert={panel.alert} onDone={close} />
          ) : (
            <CallForm loanId={panel.alert.loan_id} alert={panel.alert} onDone={close} />
          )}
        </Drawer>
      ) : null}
    </>
  );
}

function AlertItem({
  alert: a,
  showLoan,
  onPanel,
}: {
  alert: Alert;
  showLoan?: boolean;
  onPanel: (p: Panel) => void;
}) {
  const { can, me } = useActingUser();
  const [form, setForm] = useState<"snooze" | "dismiss" | null>(null);
  const live = a.status === "OPEN" || a.status === "SNOOZED";
  const own = me?.role === a.owner_role;
  return (
    <li className={`alert-item sev-${a.severity.toLowerCase()}`} data-testid={`alert-${a.rule}`}>
      <div className="alert-head">
        <SeverityChip severity={a.severity} />
        <span className="strong">
          {a.rule} {a.name}
        </span>
        {showLoan ? (
          <span>
            <Link to={`/loans/${a.loan_id}`}>{a.borrower}</Link>{" "}
            <span className="mono sub">{a.loan_number}</span>
          </span>
        ) : null}
        {showLoan && a.stage ? <StageChip stage={a.stage} /> : null}
        <AlertStatusChip status={a.status} />
      </div>
      <p className="alert-reason">{a.reason}</p>
      <p className="sub">
        Recommended: {a.recommended_action} · due {formatIsoDate(a.due_on)} · owner{" "}
        {a.owner_role === "rm" ? "RM" : "collections"}
        {a.status === "SNOOZED" && a.snoozed_until
          ? ` · snoozed until ${formatIsoDate(a.snoozed_until)}`
          : ""}
        {a.status_reason && !live ? ` · ${a.status_reason}` : ""}
      </p>
      {live ? (
        <div className="actions">
          {can("OUTREACH") && a.rule !== "AL-10" ? (
            <>
              <button
                type="button"
                className="button small"
                onClick={() => onPanel({ kind: "email", alert: a })}
                aria-label={`Reach out: ${a.rule}, ${a.borrower}`}
              >
                Reach out
              </button>
              <button
                type="button"
                className="button secondary small"
                onClick={() => onPanel({ kind: "call", alert: a })}
                aria-label={`Log call: ${a.rule}, ${a.borrower}`}
              >
                Log call
              </button>
            </>
          ) : null}
          {a.rule === "AL-10" ? (
            <Link
              className="button small"
              to={`/default-cases/${a.anchor}`}
              aria-label={`Open default case: ${a.borrower}`}
            >
              Open default case
            </Link>
          ) : null}
          {can("ALERT_ACT") && own ? (
            <>
              <button
                type="button"
                className="button secondary small"
                onClick={() => setForm(form === "snooze" ? null : "snooze")}
              >
                Snooze
              </button>
              {a.severity !== "CRITICAL" ? (
                <button
                  type="button"
                  className="button secondary small"
                  onClick={() => setForm(form === "dismiss" ? null : "dismiss")}
                >
                  Dismiss
                </button>
              ) : null}
            </>
          ) : null}
        </div>
      ) : null}
      {form ? <StatusForm alert={a} kind={form} onDone={() => setForm(null)} /> : null}
    </li>
  );
}

function StatusForm({
  alert,
  kind,
  onDone,
}: {
  alert: Alert;
  kind: "snooze" | "dismiss";
  onDone: () => void;
}) {
  const queryClient = useQueryClient();
  const [until, setUntil] = useState("");
  const [reason, setReason] = useState("");
  const save = useMutation({
    mutationFn: () =>
      kind === "snooze" ? api.snooze(alert.id, until, reason) : api.dismiss(alert.id, reason),
    onSuccess: () => {
      void queryClient.invalidateQueries();
      onDone();
    },
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate();
  };
  return (
    <form className="inline-form" onSubmit={submit} aria-label={`${kind} ${alert.rule}`}>
      {kind === "snooze" ? (
        <label className="field">
          Snooze until
          <input type="date" required value={until} onChange={(e) => setUntil(e.target.value)} />
        </label>
      ) : null}
      <label className="field">
        Reason
        <input required minLength={3} value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
      {kind === "snooze" && alert.severity === "CRITICAL" ? (
        <p className="sub">Critical alerts can be snoozed for at most 7 days.</p>
      ) : null}
      <ErrorNotice error={save.error} />
      <div className="actions">
        <button type="submit" className="button small" disabled={save.isPending}>
          {kind === "snooze" ? "Snooze" : "Dismiss"}
        </button>
        <button type="button" className="button secondary small" onClick={onDone}>
          Cancel
        </button>
      </div>
    </form>
  );
}
