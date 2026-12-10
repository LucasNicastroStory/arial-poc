import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { ErrorNotice, Loading } from "../../components/ui";
import { formatIsoDate, formatMoney } from "../../lib/format";

/** Minimal loan list. F2 replaces it with the portfolio view. */
export function LoansPage() {
  const loans = useQuery({ queryKey: ["loans"], queryFn: api.loans });
  if (loans.isPending) return <Loading what="loans" />;
  if (loans.isError) return <ErrorNotice error={loans.error} />;
  return (
    <>
      <div className="page-head">
        <div>
          <h1 className="page-title">Loans</h1>
          <p className="lede">{loans.data.length} active</p>
        </div>
      </div>
      <div className="panel flush">
        <table>
          <thead>
            <tr>
              <th scope="col">Loan no.</th>
              <th scope="col">Borrower</th>
              <th scope="col" className="num">
                Principal
              </th>
              <th scope="col" className="num">
                Rate
              </th>
              <th scope="col">Activated</th>
            </tr>
          </thead>
          <tbody>
            {loans.data.map((l) => (
              <tr key={l.id}>
                <td className="mono">
                  <Link to={`/loans/${l.id}`}>{l.loan_number}</Link>
                </td>
                <td>{l.borrower}</td>
                <td className="num">{formatMoney(l.principal)}</td>
                <td className="num">{l.annual_rate}%</td>
                <td>
                  {formatIsoDate(l.activated_at)}
                  <span className="sub"> by {l.activated_by}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
