import { useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Alert, type Outreach } from "../../api/client";
import { ErrorNotice, Loading, Notice } from "../../components/ui";
import { CONTACT_LABELS } from "../../lib/format";

/** Text with the unmatched values marked, so the sender sees exactly what failed the check. */
function Marked({ text, marks }: { text: string; marks: { start: number; end: number }[] }) {
  const parts: ReactNode[] = [];
  let at = 0;
  [...marks]
    .sort((a, b) => a.start - b.start)
    .forEach((m, i) => {
      parts.push(text.slice(at, m.start));
      parts.push(<mark key={i}>{text.slice(m.start, m.end)}</mark>);
      at = m.end;
    });
  parts.push(text.slice(at));
  return <>{parts}</>;
}

/**
 * Reach out by email (US-16): pick a loan contact, ARIAL drafts from the loan's facts, every amount
 * and date is checked (BR-305), and Send stays blocked until each unmatched value is fixed or
 * confirmed.
 */
export function OutreachComposer({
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
  const emailable = (contacts.data ?? []).filter((c) => c.email);
  const [contactId, setContactId] = useState("");
  const [draft, setDraft] = useState<Outreach | null>(null);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const chosen = contactId || emailable[0]?.id || "";

  const make = useMutation({
    mutationFn: () => api.draft(loanId, chosen, alert?.id ?? null),
    onSuccess: (d) => {
      setDraft(d);
      setSubject(d.subject);
      setBody(d.body);
    },
  });
  const update = useMutation({
    mutationFn: (extra: { confirm?: string[] }) =>
      api.editOutreach(draft?.id ?? "", { subject, body, confirm: extra.confirm ?? [] }),
    onSuccess: (d) => setDraft(d),
  });
  const send = useMutation({
    mutationFn: () => api.send(draft?.id ?? ""),
    onSuccess: (d) => {
      setDraft(d);
      void queryClient.invalidateQueries();
    },
  });

  if (contacts.isPending) return <Loading what="contacts" />;
  const edited = draft !== null && (subject !== draft.subject || body !== draft.body);
  const sent = draft?.status === "SENT";

  if (sent && draft) {
    return (
      <Notice tone="ok" title="Email sent">
        Sent to {draft.to_name} ({draft.to_address}) through the demo mail catcher.
        {alert ? " The alert is now actioned." : ""}
        <div className="actions">
          <button type="button" className="button small" onClick={onDone}>
            Done
          </button>
        </div>
      </Notice>
    );
  }

  return (
    <div className="composer">
      {alert ? (
        <p className="sub">
          {alert.rule} {alert.name}: {alert.reason}
        </p>
      ) : null}
      <label className="field">
        Recipient
        <select
          value={chosen}
          onChange={(e) => {
            setContactId(e.target.value);
            setDraft(null);
          }}
          disabled={make.isPending}
        >
          {emailable.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name ?? c.organisation} ({CONTACT_LABELS[c.role] ?? c.role}) {c.email}
            </option>
          ))}
        </select>
      </label>
      {emailable.length === 0 ? (
        <Notice tone="warn">This loan has no contact with an email address.</Notice>
      ) : null}
      {draft === null ? (
        <div className="actions">
          <button
            type="button"
            className="button"
            disabled={!chosen || make.isPending}
            onClick={() => make.mutate()}
          >
            {make.isPending ? "Drafting…" : "Draft email"}
          </button>
        </div>
      ) : (
        <>
          <label className="field">
            Subject
            <input value={subject} onChange={(e) => setSubject(e.target.value)} />
          </label>
          <label className="field">
            Body
            <textarea rows={12} value={body} onChange={(e) => setBody(e.target.value)} />
          </label>
          <section className="factcheck" aria-labelledby="factcheck-title" aria-live="polite">
            <h3 id="factcheck-title">Fact check</h3>
            {edited ? (
              <p className="sub">You changed the draft. Check it again before sending.</p>
            ) : draft.unmatched.length === 0 ? (
              <p className="ok-text">
                Every amount and date matches the loan&apos;s figures
                {draft.confirmed.length ? ` (${draft.confirmed.length} confirmed by you)` : ""}.
              </p>
            ) : (
              <>
                <p className="warn-text">
                  {draft.unmatched.length} value{draft.unmatched.length === 1 ? " is" : "s are"} not
                  in the loan&apos;s figures. Fix {draft.unmatched.length === 1 ? "it" : "them"} or
                  confirm before sending.
                </p>
                <ul className="unmatched">
                  {draft.unmatched.map((u) => (
                    <li key={`${u.field}-${u.start}`}>
                      <mark>{u.value}</mark> <span className="sub">in the {u.field}</span>{" "}
                      <button
                        type="button"
                        className="button secondary small"
                        onClick={() => update.mutate({ confirm: [u.value] })}
                        disabled={update.isPending}
                      >
                        Confirm {u.value}
                      </button>
                    </li>
                  ))}
                </ul>
                <div className="preview" aria-label="Draft with unmatched values marked">
                  <p className="strong">
                    <Marked
                      text={draft.subject}
                      marks={draft.unmatched.filter((u) => u.field === "subject")}
                    />
                  </p>
                  <p className="pre">
                    <Marked
                      text={draft.body}
                      marks={draft.unmatched.filter((u) => u.field === "body")}
                    />
                  </p>
                </div>
              </>
            )}
          </section>
          <ErrorNotice error={update.error ?? send.error ?? make.error} />
          <div className="actions">
            {edited ? (
              <button
                type="button"
                className="button secondary"
                onClick={() => update.mutate({})}
                disabled={update.isPending}
              >
                Check again
              </button>
            ) : null}
            <button
              type="button"
              className="button"
              onClick={() => send.mutate()}
              disabled={edited || !draft.can_send || send.isPending}
              title={draft.can_send ? undefined : "Fix or confirm every highlighted value first"}
            >
              Send
            </button>
          </div>
          <p className="sub">
            Drafted by {draft.model_id === "template" ? "the recorded-mode writer" : draft.model_id}{" "}
            from the loan&apos;s figures. Email goes only to the demo mail catcher.
          </p>
        </>
      )}
      {make.error ? <ErrorNotice error={make.error} /> : null}
    </div>
  );
}
