import { useQuery } from "@tanstack/react-query";
import { api, type Loan360 } from "../../api/client";
import { AsOfNote, ErrorNotice, Loading, Notice } from "../../components/ui";
import { TXN_LABELS, formatIsoDate, formatMoney } from "../../lib/format";

/** Ledger transactions, late-payment summary and total past due (US-10, FR-208). */
export function PaymentsTab({ loan }: { loan: Loan360 }) {
  const payments = useQuery({
    queryKey: ["payments", loan.id],
    queryFn: () => api.payments(loan.id),
  });
  if (payments.isPending) return <Loading what="payments" />;
  if (payments.isError) return <ErrorNotice error={payments.error} />;
  const p = payments.data;
  return (
    <>
      <div className="padded">
        <AsOfNote asOf={p.as_of} />
        <div className="grid two">
          <section aria-labelledby="past-due-title">
            <h3 id="past-due-title">Total past due</h3>
            <dl className="figures compact">
              <div>
                <dt>Unpaid installments</dt>
                <dd>
                  {formatMoney(p.past_due.installment_amount)}
                  <span className="sub">
                    {p.past_due.installments.length
                      ? ` #${p.past_due.installments.join(", #")}`
                      : " none"}
                  </span>
                </dd>
              </div>
              <div>
                <dt>Unpaid late charges</dt>
                <dd>{formatMoney(p.past_due.late_charges)}</dd>
              </div>
              <div className="total">
                <dt>Total past due</dt>
                <dd>{formatMoney(p.past_due.total)}</dd>
              </div>
              <div>
                <dt>Days past due</dt>
                <dd>
                  {p.past_due.dpd} <span className="sub">({p.past_due.bucket})</span>
                </dd>
              </div>
            </dl>
          </section>
          <section aria-labelledby="late-title">
            <h3 id="late-title">Late payments</h3>
            <dl className="figures compact">
              <div>
                <dt>Late installments, last 12 months</dt>
                <dd>{p.late_summary.late_installments_12m}</dd>
              </div>
              <div>
                <dt>Late charges assessed</dt>
                <dd>{formatMoney(p.late_summary.assessed)}</dd>
              </div>
              <div>
                <dt>Late charges paid</dt>
                <dd>{formatMoney(p.late_summary.paid)}</dd>
              </div>
              <div>
                <dt>Late charges unpaid</dt>
                <dd>{formatMoney(p.late_summary.unpaid)}</dd>
              </div>
            </dl>
          </section>
        </div>
        {p.issues.length ? (
          <Notice tone="warn" title="Ledger data issues">
            <ul>
              {p.issues.map((i) => (
                <li key={i.transaction_id + i.message}>
                  {i.transaction_id}: {i.message}
                </li>
              ))}
            </ul>
          </Notice>
        ) : null}
      </div>
      {p.ledger_found ? (
        <div
          className="scroll"
          tabIndex={0}
          role="region"
          aria-label="Payment history (scrollable)"
        >
          <table>
            <caption className="sr-only">Payment history</caption>
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">Type</th>
                <th scope="col" className="num">
                  Amount
                </th>
                <th scope="col" className="num">
                  Installment
                </th>
                <th scope="col">Transaction</th>
              </tr>
            </thead>
            <tbody>
              {[...p.transactions].reverse().map((t) => (
                <tr key={t.id}>
                  <td className="nowrap">{formatIsoDate(t.effective_date)}</td>
                  <td>{TXN_LABELS[t.type] ?? t.type}</td>
                  <td className="num">
                    {formatMoney(t.amount)}
                    {t.excess !== "0.00" ? (
                      <span className="warn-text"> ({formatMoney(t.excess)} not applied)</span>
                    ) : null}
                  </td>
                  <td className="num">#{t.installment}</td>
                  <td className="mono sub">{t.id}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {p.transactions.length === 0 ? (
            <p className="empty">No payments received by the as-of date.</p>
          ) : null}
        </div>
      ) : (
        <p className="empty">No payment data. The servicing ledger has no record of this loan.</p>
      )}
    </>
  );
}
