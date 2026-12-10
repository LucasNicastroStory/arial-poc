import type { DefaultNotice, Evidence } from "../../api/client";
import { formatIsoDate, formatMoney } from "../../lib/format";

/** Evidence for a payment default (FR-402): what the initiator and the approver both see. */
export function EvidenceView({ evidence, label }: { evidence: Evidence; label: string }) {
  const e = evidence;
  return (
    <div className="evidence">
      <dl className="figures">
        <div className="alert">
          <dt>Total past due</dt>
          <dd>
            {formatMoney(e.total)}
            <span className="sub">
              {formatMoney(e.installments_amount)} installments + {formatMoney(e.late_charges)} late
              charges
            </span>
          </dd>
        </div>
        <div>
          <dt>Days past due</dt>
          <dd>
            {e.dpd}
            <span className="sub">as of {formatIsoDate(e.as_of)}</span>
          </dd>
        </div>
        <div>
          <dt>Cure period</dt>
          <dd>{e.cure_days != null ? `${e.cure_days} days` : "Not stated"}</dd>
        </div>
        <div>
          <dt>Default rate</dt>
          <dd>{e.default_rate != null ? `${e.default_rate}%` : "Not stated"}</dd>
        </div>
      </dl>
      <table>
        <caption className="sr-only">{label}: past-due installments</caption>
        <thead>
          <tr>
            <th scope="col">Installment</th>
            <th scope="col">Due date</th>
            <th scope="col" className="num">
              Amount past due
            </th>
          </tr>
        </thead>
        <tbody>
          {e.lines.map((x) => (
            <tr key={x.number}>
              <td>#{x.number}</td>
              <td>{formatIsoDate(x.due_date)}</td>
              <td className="num">{formatMoney(x.amount)}</td>
            </tr>
          ))}
          <tr>
            <td colSpan={2}>Unpaid late charges</td>
            <td className="num">{formatMoney(e.late_charges)}</td>
          </tr>
          <tr className="total">
            <th scope="row" colSpan={2}>
              Total past due
            </th>
            <td className="num">{formatMoney(e.total)}</td>
          </tr>
        </tbody>
      </table>
      <dl className="terms parties">
        <div>
          <dt>Borrower notice address</dt>
          <dd>
            {e.borrower_notice?.address ?? "Not on file: add a borrower notice contact first"}
          </dd>
        </div>
        <div>
          <dt>Copies to</dt>
          <dd>
            {e.guarantors.length
              ? e.guarantors.map((g) => g.name || g.organisation).join("; ")
              : "No guarantors"}
          </dd>
        </div>
      </dl>
    </div>
  );
}

/** The notice of default as it will read (BR-404). The PDF is generated on approval. */
export function NoticePreview({ notice }: { notice: DefaultNotice }) {
  const n = notice;
  const date = formatIsoDate(n.notice_date);
  return (
    <article
      className="letter"
      aria-label={n.draft ? "Draft notice of default" : "Notice of default"}
    >
      {n.draft ? <p className="letter-draft">Draft. Dated and signed on approval.</p> : null}
      <p>
        {n.lender_name}
        <br />
        {n.lender_address}
      </p>
      <p>{date}</p>
      <p>
        <strong>{n.borrower_name}</strong>
        <br />
        {n.borrower_address}
      </p>
      <h3>Notice of default</h3>
      <dl className="terms">
        <div>
          <dt>Loan number</dt>
          <dd className="mono">{n.loan_number}</dd>
        </div>
        <div>
          <dt>Note dated</dt>
          <dd>{n.note_date ? formatIsoDate(n.note_date) : "Not on file"}</dd>
        </div>
        <div>
          <dt>Original principal</dt>
          <dd>{formatMoney(n.original_principal)}</dd>
        </div>
      </dl>
      <p>
        The Borrower has failed to pay installments {n.lines.map((x) => `#${x.number}`).join(", ")}{" "}
        when due. Total amount past due as of {date}: <strong>{formatMoney(n.total)}</strong>,
        including {formatMoney(n.late_charges)} of unpaid late charges.
      </p>
      <p>
        The Borrower has{" "}
        <strong>
          {n.cure_days != null ? `${n.cure_days} days` : "the cure period in the Loan Agreement"}
        </strong>{" "}
        from the date of this notice to pay in full. If not paid, interest may accrue at the default
        rate of{" "}
        <strong>{n.default_rate != null ? `${n.default_rate}%` : "the Note's default rate"}</strong>{" "}
        per year.
      </p>
      <p className="sub">{n.reservation}</p>
      <p>By: {n.draft ? "the approving credit officer" : `${n.signer_name}, ${n.signer_title}`}</p>
      {n.copies.length ? (
        <p className="sub">
          Copies to:{" "}
          {n.copies
            .map((c) => `${c.name || c.organisation} (${c.address ?? "Address on file"})`)
            .join("; ")}
        </p>
      ) : null}
      <p className="letter-footer">{n.footer}</p>
    </article>
  );
}
