import { useQuery } from "@tanstack/react-query";
import { api, downloadFile, type Loan360 } from "../../api/client";
import { AsOfNote, ErrorNotice, InstallmentChip, Loading } from "../../components/ui";
import { formatIsoDate, formatMoney } from "../../lib/format";
import { ScheduleChart } from "./ScheduleChart";

/** Schedule with status, chart, totals and CSV export (US-09, FR-205 to FR-207). */
export function ScheduleTab({ loan }: { loan: Loan360 }) {
  const schedule = useQuery({
    queryKey: ["schedule", loan.id],
    queryFn: () => api.schedule(loan.id),
  });
  if (schedule.isPending) return <Loading what="the schedule" />;
  if (schedule.isError) return <ErrorNotice error={schedule.error} />;
  const s = schedule.data;
  const download = () =>
    void downloadFile(
      `/loans/${loan.id}/schedule.csv`,
      `schedule_${loan.loan_number}_${s.as_of}.csv`,
    );
  return (
    <>
      <div className="panel-head padded split-head">
        <div>
          <AsOfNote asOf={s.as_of} />
          <dl className="totals">
            <div>
              <dt>Installments</dt>
              <dd>{s.rows.length}</dd>
            </div>
            <div>
              <dt>Total interest</dt>
              <dd>{formatMoney(s.totals.interest)}</dd>
            </div>
            <div>
              <dt>Total payments</dt>
              <dd>{formatMoney(s.totals.payments)}</dd>
            </div>
          </dl>
        </div>
        <button type="button" className="button secondary small" onClick={download}>
          Export CSV
        </button>
      </div>
      <div className="padded">
        <ScheduleChart rows={s.rows} />
      </div>
      <div className="scroll" tabIndex={0} role="region" aria-label="Payment schedule (scrollable)">
        <table className="schedule">
          <caption className="sr-only">Payment schedule for loan {loan.loan_number}</caption>
          <thead>
            <tr>
              <th scope="col" className="num">
                #
              </th>
              <th scope="col">Due</th>
              <th scope="col" className="num">
                Payment
              </th>
              <th scope="col" className="num">
                Interest
              </th>
              <th scope="col" className="num">
                Principal
              </th>
              <th scope="col" className="num">
                Interest %
              </th>
              <th scope="col" className="num">
                Principal %
              </th>
              <th scope="col" className="num">
                Ending balance
              </th>
              <th scope="col">Status</th>
              <th scope="col">Paid</th>
            </tr>
          </thead>
          <tbody>
            {s.rows.map((r) => (
              <tr key={r.number} className={r.balloon ? "balloon" : undefined}>
                <td className="num">{r.number}</td>
                <td className="nowrap">
                  {formatIsoDate(r.due_date)}
                  {r.balloon ? <span className="chip info tag">Balloon</span> : null}
                </td>
                <td className="num">{formatMoney(r.payment)}</td>
                <td className="num">{formatMoney(r.interest)}</td>
                <td className="num">{formatMoney(r.principal)}</td>
                <td className="num">{r.interest_pct}</td>
                <td className="num">{r.principal_pct}</td>
                <td className="num">{formatMoney(r.closing_balance)}</td>
                <td>
                  <InstallmentChip status={r.status} />
                </td>
                <td className="nowrap">
                  {r.paid_date ? (
                    <>
                      {formatIsoDate(r.paid_date)}
                      {r.days_late && r.days_late > 0 ? (
                        <span className="sub"> {r.days_late} days late</span>
                      ) : null}
                    </>
                  ) : r.applied !== "0.00" ? (
                    <span className="sub">{formatMoney(r.applied)} received</span>
                  ) : (
                    "—"
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
