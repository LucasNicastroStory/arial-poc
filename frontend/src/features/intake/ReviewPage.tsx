import { useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Field } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { ErrorNotice, Loading, Notice, StatusChip } from "../../components/ui";
import { DOC_LABELS, formatConfidence, formatMoney } from "../../lib/format";
import { DeclineForm } from "./DeclineForm";
import { PageViewer } from "./PageViewer";
import { ResolveForm } from "./ResolveForm";

export function displayValue(f: Pick<Field, "value" | "value_type">): string {
  if (f.value_type === "money") return formatMoney(f.value);
  if (f.value_type === "pct") return `${f.value}%`;
  return f.value;
}

export function ReviewPage() {
  const { id = "" } = useParams();
  const { can } = useActingUser();
  const writer = can("INTAKE_WRITE");
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const intake = useQuery({ queryKey: ["intake", id], queryFn: () => api.intake(id) });
  const fields = useQuery({ queryKey: ["fields", id], queryFn: () => api.fields(id) });
  const [selected, setSelected] = useState<string | null>(null);
  const [showAll, setShowAll] = useState(false);

  const flagged = useMemo(
    () => (fields.data ?? []).filter((f) => f.flags.some((fl) => fl.status === "OPEN")),
    [fields.data],
  );
  const resolved = useMemo(
    () =>
      (fields.data ?? []).filter(
        (f) => f.flags.length && f.flags.every((fl) => fl.status !== "OPEN"),
      ),
    [fields.data],
  );

  const activate = useMutation({
    mutationFn: () => api.activate(id),
    onSuccess: (loan) => {
      void queryClient.invalidateQueries();
      navigate(`/loans/${loan.id}`);
    },
  });

  if (intake.isPending || fields.isPending) return <Loading what="the review" />;
  if (intake.isError) return <ErrorNotice error={intake.error} />;
  if (fields.isError) return <ErrorNotice error={fields.error} />;

  const it = intake.data;
  const selectedId = selected ?? flagged[0]?.id ?? fields.data[0]?.id ?? null;
  const current = fields.data.find((f) => f.id === selectedId) ?? null;
  const open = flagged.length;
  const onResolved = (updated: Field[]) => {
    queryClient.setQueryData(["fields", id], updated);
    void queryClient.invalidateQueries({ queryKey: ["intake", id] });
  };

  return (
    <>
      <div className="page-head">
        <div>
          <p className="crumbs">
            <Link to="/intake">Intake queue</Link> /{" "}
            <Link to={`/intakes/${id}`}>{it.borrower ?? "Intake"}</Link>
          </p>
          <h1 className="page-title">Data review</h1>
          <p className="lede">
            {it.loan_number ? <span className="mono">Loan {it.loan_number}</span> : null}{" "}
            <StatusChip status={it.status} />
          </p>
        </div>
        {writer && it.status === "DATA_REVIEW" ? (
          <div className="actions">
            <span className={`flagcount ${open ? "warn" : "ok"}`} role="status">
              {open
                ? `${open} ${open === 1 ? "field needs" : "fields need"} attention`
                : "All flags resolved"}
            </span>
            <button
              type="button"
              onClick={() => activate.mutate()}
              disabled={!it.can_activate || activate.isPending}
              title={it.can_activate ? undefined : "Resolve every flag first"}
            >
              Activate loan
            </button>
          </div>
        ) : null}
      </div>
      <ErrorNotice error={activate.error} />
      {it.status !== "DATA_REVIEW" ? (
        <Notice tone="info">This intake is not in data review ({it.status}).</Notice>
      ) : null}

      <div className="review">
        <div className="review-list">
          <section aria-labelledby="attention-title">
            <h2 id="attention-title" className="list-title">
              Needs attention <span className="count">{open}</span>
            </h2>
            {open === 0 ? <p className="empty small">Nothing is flagged.</p> : null}
            {flagged.map((f) => (
              <article
                key={f.id}
                className={`field-card flagged ${f.id === selectedId ? "selected" : ""}`}
                data-testid={`flagged-${f.key}`}
              >
                <button type="button" className="field-head" onClick={() => setSelected(f.id)}>
                  <span className="field-label">{f.label}</span>
                  <span className="field-doc">
                    {DOC_LABELS[f.doc_type] ?? f.doc_type}, page {f.page}
                  </span>
                  <span className="field-value">{displayValue(f)}</span>
                </button>
                {f.flags
                  .filter((fl) => fl.status === "OPEN")
                  .map((fl) => (
                    <div key={fl.id} className="flag">
                      <p className="flag-message">
                        <span className="rule">{fl.rule}</span> {fl.message}
                      </p>
                      {writer ? (
                        <ResolveForm intakeId={id} field={f} flag={fl} onResolved={onResolved} />
                      ) : null}
                    </div>
                  ))}
              </article>
            ))}
          </section>

          {resolved.length ? (
            <section aria-labelledby="resolved-title">
              <h2 id="resolved-title" className="list-title">
                Resolved <span className="count">{resolved.length}</span>
              </h2>
              {resolved.map((f) => (
                <button
                  key={f.id}
                  type="button"
                  className={`field-row ${f.id === selectedId ? "selected" : ""}`}
                  onClick={() => setSelected(f.id)}
                >
                  <span className="field-label">{f.label}</span>
                  <span className="field-value">{displayValue(f)}</span>
                  <span className="sub">
                    {f.flags
                      .map((fl) => `${fl.resolution?.toLowerCase()} by ${fl.resolved_by}`)
                      .join("; ")}
                    {fl_reason(f)}
                  </span>
                </button>
              ))}
            </section>
          ) : null}

          <section aria-labelledby="all-title">
            <h2 id="all-title" className="list-title">
              <button
                type="button"
                className="link-button"
                onClick={() => setShowAll((v) => !v)}
                aria-expanded={showAll}
              >
                {showAll ? "Hide" : "Show"} all {fields.data.length} fields
              </button>
            </h2>
            {showAll
              ? fields.data.map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    className={`field-row ${f.id === selectedId ? "selected" : ""}`}
                    onClick={() => setSelected(f.id)}
                  >
                    <span className="field-label">{f.label}</span>
                    <span className="field-value">{displayValue(f)}</span>
                    <span className="sub">
                      {DOC_LABELS[f.doc_type] ?? f.doc_type} · confidence{" "}
                      {formatConfidence(f.confidence)}
                      {f.corrected ? ` · corrected from ${f.original_value}` : ""}
                    </span>
                  </button>
                ))
              : null}
          </section>
        </div>

        <div className="review-viewer">
          {current ? (
            <PageViewer
              documentId={current.document_id}
              filename={current.filename}
              page={current.page}
              highlight={current.highlight}
              sourceText={current.source_text}
            />
          ) : (
            <p className="empty">Select a field to see its source.</p>
          )}
        </div>
      </div>

      {writer && it.status === "DATA_REVIEW" ? (
        <DeclineForm
          intakeId={id}
          onDone={() => {
            void queryClient.invalidateQueries();
            navigate(`/intakes/${id}`);
          }}
        />
      ) : null}
    </>
  );
}

function fl_reason(f: Field): string {
  const reasons = f.flags.map((fl) => fl.reason).filter(Boolean);
  return reasons.length ? ` · “${reasons.join("; ")}”` : "";
}
