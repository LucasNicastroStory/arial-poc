import { useQuery } from "@tanstack/react-query";
import { api, type Loan360 } from "../../api/client";
import { AsOfNote, ErrorNotice, Loading, StageChip } from "../../components/ui";
import { STAGE_LABELS, formatIsoDate } from "../../lib/format";

const KIND_LABELS: Record<string, string> = {
  FUNDED: "Funding",
  FIRST_PAYMENT: "Payment",
  LATE_PAYMENT: "Late payment",
  PAST_DUE: "Past due",
  EMAIL: "Email",
  CALL: "Call",
  DEFAULT: "Default",
  STAGE: "Stage",
};

/** Stage history (BR-301) and key events, newest first (US-14). */
export function TimelineTab({ loan }: { loan: Loan360 }) {
  const timeline = useQuery({
    queryKey: ["timeline", loan.id],
    queryFn: () => api.timeline(loan.id),
  });
  if (timeline.isPending) return <Loading what="the timeline" />;
  if (timeline.isError) return <ErrorNotice error={timeline.error} />;
  const t = timeline.data;
  return (
    <div className="padded">
      <AsOfNote asOf={t.as_of} />
      <h3>Journey stages</h3>
      <ol className="stage-periods">
        {[...t.stages].reverse().map((p) => (
          <li key={p.start}>
            <StageChip stage={p.stage} />{" "}
            <span className="sub">
              {formatIsoDate(p.start)} to {p.end ? formatIsoDate(p.end) : "now"}
            </span>
          </li>
        ))}
      </ol>
      <h3>Events</h3>
      <ol className="events">
        {t.events.map((e, i) => (
          <li key={`${e.date}-${i}`} className={`event ${e.kind.toLowerCase()}`}>
            <span className="event-date nowrap">{formatIsoDate(e.date)}</span>
            <span className="event-kind">{KIND_LABELS[e.kind] ?? e.kind}</span>
            <span>
              <span className="strong">
                {e.kind === "STAGE"
                  ? `Stage: ${STAGE_LABELS[e.ref.stage ?? ""] ?? e.title}`
                  : e.title}
              </span>
              {e.detail ? <span className="sub"> {e.detail}</span> : null}
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}
