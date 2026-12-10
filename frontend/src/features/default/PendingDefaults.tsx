import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { AsOfNote, ErrorNotice, Loading } from "../../components/ui";
import { formatIsoDate, formatMoney } from "../../lib/format";

/** Credit officer's My Work: default cases waiting for a decision, oldest first (US-20). */
export function PendingDefaults({ asOf }: { asOf: string | undefined }) {
  const { me } = useActingUser();
  const cases = useQuery({
    queryKey: ["default-cases", "PENDING_APPROVAL"],
    queryFn: () => api.defaultCases("PENDING_APPROVAL"),
  });
  if (cases.isPending) return <Loading what="your work" />;
  if (cases.isError) return <ErrorNotice error={cases.error} />;
  const rows = cases.data;
  return (
    <>
      <div className="page-head">
        <div>
          <h1 className="page-title">My work</h1>
          <p className="lede">
            {rows.length} default case{rows.length === 1 ? "" : "s"} awaiting a credit officer
          </p>
          {asOf ? <AsOfNote asOf={asOf} /> : null}
        </div>
      </div>
      <section className="panel flush" aria-labelledby="pending-title">
        <div className="panel-head padded">
          <h2 id="pending-title">Defaults awaiting your decision</h2>
        </div>
        {rows.length ? (
          <table>
            <caption className="sr-only">Default cases pending approval</caption>
            <thead>
              <tr>
                <th scope="col">Borrower</th>
                <th scope="col">Loan</th>
                <th scope="col" className="num">
                  DPD at initiation
                </th>
                <th scope="col" className="num">
                  Past due at initiation
                </th>
                <th scope="col">Initiated</th>
                <th scope="col">
                  <span className="sr-only">Open</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((c) => (
                <tr key={c.id}>
                  <td>{c.borrower}</td>
                  <td className="mono">{c.loan_number}</td>
                  <td className="num">{c.dpd ?? "—"}</td>
                  <td className="num">{formatMoney(c.total_past_due)}</td>
                  <td>
                    {formatIsoDate(c.initiated_on)} by {c.initiated_by_name}
                    {c.initiated_by === me?.id ? <span className="sub"> (you)</span> : null}
                  </td>
                  <td className="action">
                    <Link to={`/default-cases/${c.id}`} aria-label={`Open case: ${c.borrower}`}>
                      Open case
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="empty">No default cases are waiting.</p>
        )}
      </section>
    </>
  );
}
