import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Contact, type ContactPatch, type Loan360 } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { ErrorNotice, Loading } from "../../components/ui";
import { CONTACT_LABELS, DOC_LABELS, formatDateTime } from "../../lib/format";
import type { SourceView } from "./SourceDrawer";

const EDITABLE = ["name", "title", "organisation", "email", "phone", "address"] as const;
type Editable = (typeof EDITABLE)[number];
const LABELS: Record<Editable, string> = {
  name: "Name",
  title: "Title",
  organisation: "Organisation",
  email: "Email",
  phone: "Phone",
  address: "Address",
};

/** Contacts with notice labels, sources, and edits that keep the original (US-08, FR-204). */
export function ContactsTab({
  loan,
  onSource,
}: {
  loan: Loan360;
  onSource: (v: SourceView) => void;
}) {
  const { can, me } = useActingUser();
  const canEdit = can("CONTACT_EDIT");
  const contacts = useQuery({
    queryKey: ["contacts", loan.id],
    queryFn: () => api.contacts(loan.id),
  });
  const [editing, setEditing] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  if (contacts.isPending) return <Loading what="contacts" />;
  if (contacts.isError) return <ErrorNotice error={contacts.error} />;

  return (
    <>
      {canEdit ? (
        <div className="panel-head padded split-head">
          <p className="sub">Edits keep the extracted value and are recorded in the audit trail.</p>
          {adding ? null : (
            <button type="button" className="button small" onClick={() => setAdding(true)}>
              Add contact
            </button>
          )}
        </div>
      ) : null}
      {adding ? <ContactForm loanId={loan.id} onDone={() => setAdding(false)} /> : null}
      <ul className="contact-list">
        {contacts.data.map((c) => (
          <li key={c.id} className="contact">
            <div className="contact-main">
              <p className="contact-role">
                {CONTACT_LABELS[c.role] ?? c.role}
                {c.is_notice ? <span className="chip info tag">Formal notices</span> : null}
                {c.origin === "USER" ? <span className="chip muted tag">Added</span> : null}
              </p>
              {editing === c.id ? (
                <ContactForm loanId={loan.id} contact={c} onDone={() => setEditing(null)} />
              ) : (
                <ContactDetails contact={c} />
              )}
            </div>
            <div className="contact-side">
              {c.sources.map((s) => (
                <button
                  key={s.field_id}
                  type="button"
                  className="link-button"
                  onClick={() =>
                    onSource({
                      title: `${CONTACT_LABELS[c.role] ?? c.role}: source`,
                      documentId: s.document_id,
                      filename: s.filename,
                      page: s.page,
                      highlight: s.highlight,
                      sourceText: s.source_text,
                    })
                  }
                >
                  {DOC_LABELS[s.doc_type] ?? s.doc_type}, p. {s.page}
                </button>
              ))}
              {c.sources.length === 0 ? (
                <span className="sub">
                  {c.origin === "USER" ? "Added by a user" : "Bank record"}
                </span>
              ) : null}
              {canEdit && editing !== c.id ? (
                <button
                  type="button"
                  className="button secondary small"
                  aria-label={`Edit ${c.name ?? c.organisation ?? "contact"}`}
                  onClick={() => setEditing(c.id)}
                >
                  Edit
                </button>
              ) : null}
            </div>
          </li>
        ))}
      </ul>
      {!canEdit && me ? (
        <p className="sub padded">Your role can view contacts but not change them.</p>
      ) : null}
    </>
  );
}

function ContactDetails({ contact: c }: { contact: Contact }) {
  return (
    <>
      <p className="strong">
        {c.name ?? c.organisation ?? "—"}
        {c.title ? <span className="sub">, {c.title}</span> : null}
      </p>
      {c.name && c.organisation ? <p className="sub">{c.organisation}</p> : null}
      <p className="contact-lines">
        {c.email ? <a href={`mailto:${c.email}`}>{c.email}</a> : null}
        {c.phone ? <span>{c.phone}</span> : null}
        {c.address ? <span>{c.address}</span> : null}
      </p>
      {c.original ? (
        <p className="original">
          Changed{c.updated_by ? ` by ${c.updated_by}` : ""}
          {c.updated_at ? ` on ${formatDateTime(c.updated_at)}` : ""}. Extracted:{" "}
          {EDITABLE.filter((k) => (c.original?.[k] ?? null) !== (c[k] ?? null))
            .map((k) => `${LABELS[k].toLowerCase()} ${c.original?.[k] ?? "(blank)"}`)
            .join("; ")}
        </p>
      ) : null}
    </>
  );
}

function ContactForm({
  loanId,
  contact,
  onDone,
}: {
  loanId: string;
  contact?: Contact;
  onDone: () => void;
}) {
  const queryClient = useQueryClient();
  const [role, setRole] = useState(contact?.role ?? "BORROWER_SECONDARY");
  const [values, setValues] = useState<Record<Editable, string>>(
    () =>
      Object.fromEntries(EDITABLE.map((k) => [k, contact?.[k] ?? ""])) as Record<Editable, string>,
  );
  const save = useMutation({
    mutationFn: () => {
      if (contact) {
        const changed: ContactPatch = {};
        for (const k of EDITABLE) {
          if ((contact[k] ?? "") !== values[k]) changed[k] = values[k] || null;
        }
        return api.editContact(loanId, contact.id, changed);
      }
      const body = Object.fromEntries(EDITABLE.map((k) => [k, values[k] || null])) as Record<
        Editable,
        string | null
      >;
      return api.addContact(loanId, { role, ...body });
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["contacts", loanId] });
      onDone();
    },
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate();
  };
  const idp = contact?.id ?? "new";
  return (
    <form
      className="contact-form"
      onSubmit={submit}
      aria-label={contact ? "Edit contact" : "Add contact"}
    >
      {contact ? null : (
        <label className="field">
          Role
          <select value={role} onChange={(e) => setRole(e.target.value)}>
            {Object.entries(CONTACT_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
      )}
      <div className="form-grid">
        {EDITABLE.map((k) => (
          <label key={k} className="field" htmlFor={`${idp}-${k}`}>
            {LABELS[k]}
            <input
              id={`${idp}-${k}`}
              type={k === "email" ? "email" : "text"}
              value={values[k]}
              onChange={(e) => setValues((v) => ({ ...v, [k]: e.target.value }))}
            />
          </label>
        ))}
      </div>
      <ErrorNotice error={save.error} />
      <div className="actions">
        <button type="submit" className="button small" disabled={save.isPending}>
          {contact ? "Save" : "Add"}
        </button>
        <button type="button" className="button secondary small" onClick={onDone}>
          Cancel
        </button>
      </div>
    </form>
  );
}
