import { useQuery } from "@tanstack/react-query";
import { api, type Loan360, type Term } from "../../api/client";
import { AsOfNote, ErrorNotice, Loading } from "../../components/ui";
import { DOC_LABELS, formatIsoDate, formatMoney } from "../../lib/format";
import type { SourceView } from "./SourceDrawer";
import { AlertList } from "../alerts/AlertList";

const MONEY_TYPES = new Set(["money"]);

function termValue(t: Term): string {
  if (MONEY_TYPES.has(t.value_type)) return formatMoney(t.value.replaceAll(",", ""));
  if (t.value_type === "date") return formatIsoDate(t.value);
  if (t.value_type === "pct") return `${t.value}%`;
  return t.value;
}

function sourceOf(t: Term): SourceView {
  return {
    title: `${t.label}: source`,
    documentId: t.source.document_id,
    filename: t.source.filename,
    page: t.source.page,
    highlight: t.source.highlight,
    sourceText: t.source.source_text,
  };
}

/** Key figures, payoff, brief and every extracted term with its source (US-07, US-11, US-12). */
export function Overview({ loan, onSource }: { loan: Loan360; onSource: (v: SourceView) => void }) {
  const f = loan.figures;
  const next = f.next_installment;
  return (
    <div className="overview">
      <section className="panel" aria-labelledby="figures-title">
        <div className="panel-head">
          <h2 id="figures-title">Key figures</h2>
          <AsOfNote asOf={loan.as_of} />
        </div>
        <dl className="figures">
          <div>
            <dt>Original principal</dt>
            <dd>{formatMoney(f.original_principal)}</dd>
          </div>
          <div>
            <dt>Outstanding principal</dt>
            <dd>
              {formatMoney(f.outstanding_principal)}
              <span className="sub"> {f.pct_repaid}% repaid</span>
            </dd>
          </div>
          <div>
            <dt>Interest rate</dt>
            <dd>
              {f.annual_rate}% fixed
              {f.default_rate ? <span className="sub"> default rate {f.default_rate}%</span> : null}
            </dd>
          </div>
          <div>
            <dt>Next installment</dt>
            <dd>
              {next ? (
                <>
                  {formatMoney(next.payment)} on {formatIsoDate(next.due_date)}
                  <span className="sub">
                    {" "}
                    #{next.number}: interest {formatMoney(next.interest)} ({next.interest_pct}%),
                    principal {formatMoney(next.principal)} ({next.principal_pct}%)
                  </span>
                </>
              ) : (
                "None"
              )}
            </dd>
          </div>
          <div className={f.total_past_due !== "0.00" ? "alert" : undefined}>
            <dt>Total past due</dt>
            <dd>
              {formatMoney(f.total_past_due)}
              {f.total_past_due !== "0.00" ? (
                <span className="sub">
                  {" "}
                  {formatMoney(f.past_due_installments)} installments +{" "}
                  {formatMoney(f.unpaid_late_charges)} late charges
                </span>
              ) : null}
            </dd>
          </div>
          <div>
            <dt>Days to maturity</dt>
            <dd>
              {f.days_to_maturity}
              <span className="sub"> matures {formatIsoDate(f.maturity_date)}</span>
              {f.balloon ? (
                <span className="sub">
                  balloon {formatMoney(f.balloon.amount)} (#{f.balloon.number})
                </span>
              ) : null}
            </dd>
          </div>
          <div>
            <dt>Payoff estimate</dt>
            <dd>{formatMoney(f.payoff)}</dd>
          </div>
          <div>
            <dt>Last contact</dt>
            <dd>{f.last_contact ? formatIsoDate(f.last_contact) : "No contact recorded"}</dd>
          </div>
        </dl>
      </section>

      <AlertsPanel loanId={loan.id} />

      <div className="grid two">
        <BriefPanel loanId={loan.id} onSource={onSource} />
        <PayoffPanel loanId={loan.id} />
      </div>

      {loan.panels.map((p) => (
        <section key={p.id} className="panel" aria-labelledby={`panel-${p.id}-title`}>
          <div className="panel-head">
            <h2 id={`panel-${p.id}-title`}>{p.title}</h2>
          </div>
          <dl className="terms sourced">
            {p.items.map((t) => (
              <div key={t.source.field_id}>
                <dt>{t.label}</dt>
                <dd>
                  <span className="term-value">{termValue(t)}</span>
                  {t.corrected ? (
                    <span className="sub"> (corrected from {t.original_value})</span>
                  ) : null}
                  <button
                    type="button"
                    className="link-button source-link"
                    aria-label={`${DOC_LABELS[t.source.doc_type] ?? t.source.doc_type}, p. ${t.source.page}: source of ${t.label}`}
                    onClick={() => onSource(sourceOf(t))}
                  >
                    {DOC_LABELS[t.source.doc_type] ?? t.source.doc_type}, p. {t.source.page}
                  </button>
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  );
}

function PayoffPanel({ loanId }: { loanId: string }) {
  const payoff = useQuery({ queryKey: ["payoff", loanId], queryFn: () => api.payoff(loanId) });
  return (
    <section className="panel" aria-labelledby="payoff-title">
      <div className="panel-head">
        <h2 id="payoff-title">Payoff estimate</h2>
      </div>
      {payoff.isPending ? <Loading what="the payoff estimate" /> : null}
      <ErrorNotice error={payoff.error} />
      {payoff.data ? (
        <>
          <dl className="figures compact">
            <div>
              <dt>Outstanding principal</dt>
              <dd>{formatMoney(payoff.data.outstanding_principal)}</dd>
            </div>
            <div>
              <dt>Unpaid scheduled interest</dt>
              <dd>{formatMoney(payoff.data.unpaid_scheduled_interest)}</dd>
            </div>
            <div>
              <dt>
                Interest accrued since last due date ({payoff.data.days_accrued} days at{" "}
                {formatMoney(payoff.data.per_diem)})
              </dt>
              <dd>{formatMoney(payoff.data.accrued_interest)}</dd>
            </div>
            <div>
              <dt>Unpaid late charges</dt>
              <dd>{formatMoney(payoff.data.unpaid_late_charges)}</dd>
            </div>
            <div className="total">
              <dt>Payoff estimate</dt>
              <dd>{formatMoney(payoff.data.total)}</dd>
            </div>
          </dl>
          <p className="estimate">{payoff.data.label}</p>
          <AsOfNote asOf={payoff.data.as_of} />
        </>
      ) : null}
    </section>
  );
}

function BriefPanel({ loanId, onSource }: { loanId: string; onSource: (v: SourceView) => void }) {
  const brief = useQuery({ queryKey: ["brief", loanId], queryFn: () => api.brief(loanId) });
  return (
    <section className="panel brief" aria-labelledby="brief-title">
      <div className="panel-head">
        <h2 id="brief-title">Loan brief</h2>
      </div>
      {brief.data ? (
        <p className="sub brief-note">
          Written by{" "}
          {brief.data.model_id === "template" ? "the recorded-mode writer" : brief.data.model_id}{" "}
          from the loan&apos;s figures. Every amount and date is checked against them.
        </p>
      ) : null}
      {brief.isPending ? <Loading what="the brief" /> : null}
      <ErrorNotice error={brief.error} />
      {brief.data ? (
        <ol className="brief-points">
          {brief.data.points.map((p, i) => (
            <li key={i}>
              <span>{p.text}</span>
              <span className="brief-sources">
                {p.sources.map((s) => {
                  const { document_id: documentId, page } = s;
                  return s.kind === "document" && documentId && page ? (
                    <button
                      key={s.ref}
                      type="button"
                      className="link-button source-link"
                      onClick={() =>
                        onSource({ title: "Brief source", documentId, filename: s.label, page })
                      }
                    >
                      {s.label}
                    </button>
                  ) : (
                    <span key={s.ref} className="source-tag">
                      {s.label}
                    </span>
                  );
                })}
              </span>
            </li>
          ))}
        </ol>
      ) : null}
    </section>
  );
}

function AlertsPanel({ loanId }: { loanId: string }) {
  const alerts = useQuery({
    queryKey: ["loan-alerts", loanId],
    queryFn: () => api.loanAlerts(loanId),
  });
  const live = (alerts.data ?? []).filter((a) => a.status === "OPEN" || a.status === "SNOOZED");
  const closed = (alerts.data ?? []).filter((a) => a.status !== "OPEN" && a.status !== "SNOOZED");
  return (
    <section className="panel" aria-labelledby="alerts-title">
      <div className="panel-head">
        <h2 id="alerts-title">Alerts</h2>
        <p className="sub">
          {live.length} open
          {closed.length ? `, ${closed.length} closed` : ""}
        </p>
      </div>
      {alerts.isPending ? <Loading what="alerts" /> : null}
      <ErrorNotice error={alerts.error} />
      {alerts.data ? <AlertList alerts={live} empty="No open alerts." /> : null}
      {closed.length ? (
        <details className="closed-alerts">
          <summary>Closed alerts ({closed.length})</summary>
          <AlertList alerts={closed} empty="" />
        </details>
      ) : null}
    </section>
  );
}
