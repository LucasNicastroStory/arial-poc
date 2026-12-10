import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { ErrorNotice, Loading, StatusChip } from "../../components/ui";
import { formatIsoDate, formatMoney } from "../../lib/format";

export function QueuePage() {
  const { can } = useActingUser();
  const navigate = useNavigate();
  const queue = useQuery({ queryKey: ["queue"], queryFn: api.queue, enabled: can("INTAKE_READ") });
  const start = useMutation({
    mutationFn: api.startFromQueue,
    onSuccess: (intake) => navigate(`/intakes/${intake.id}`),
  });
  const create = useMutation({
    mutationFn: api.createIntake,
    onSuccess: (intake) => navigate(`/intakes/${intake.id}`),
  });

  if (!can("INTAKE_READ")) {
    return <p className="empty">The intake queue is for operations analysts.</p>;
  }
  const waiting = queue.data?.filter((p) => p.state === "WAITING").length ?? 0;

  return (
    <>
      <div className="page-head">
        <div>
          <h1 className="page-title">Intake queue</h1>
          <p className="lede">
            {queue.data ? `${waiting} of ${queue.data.length} packages waiting` : " "}
          </p>
        </div>
        <button
          type="button"
          className="secondary"
          onClick={() => create.mutate()}
          disabled={create.isPending}
        >
          Upload a package
        </button>
      </div>
      <ErrorNotice error={start.error ?? create.error ?? queue.error} />
      {queue.isPending ? (
        <Loading what="the queue" />
      ) : (
        <div className="panel flush">
          <table>
            <thead>
              <tr>
                <th scope="col">Borrower</th>
                <th scope="col">Loan no.</th>
                <th scope="col" className="num">
                  Principal
                </th>
                <th scope="col" className="num">
                  PDFs
                </th>
                <th scope="col">Received</th>
                <th scope="col">Source</th>
                <th scope="col">
                  <span className="sr-only">Action</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {(queue.data ?? []).map((p) => (
                <tr key={p.key}>
                  <td>
                    <div className="strong">{p.borrower}</div>
                    {p.note ? <div className="sub">{p.note}</div> : null}
                  </td>
                  <td className="mono">{p.loan_number}</td>
                  <td className="num">{formatMoney(p.principal)}</td>
                  <td className="num">{p.pdf_count}</td>
                  <td>{formatIsoDate(p.received)}</td>
                  <td>{p.source}</td>
                  <td className="action">
                    {p.state === "WAITING" ? (
                      <button
                        type="button"
                        onClick={() => start.mutate(p.key)}
                        disabled={start.isPending}
                        aria-label={`Start intake for ${p.borrower}`}
                      >
                        Start intake
                      </button>
                    ) : p.state === "ACTIVATED" && p.loan_id ? (
                      <Link to={`/loans/${p.loan_id}`}>View loan</Link>
                    ) : (
                      <span className="inline">
                        <StatusChip status={p.intake_status ?? p.state} />
                        <Link to={`/intakes/${p.intake_id}`}>Open</Link>
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
