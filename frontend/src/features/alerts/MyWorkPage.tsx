import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { AsOfNote, ErrorNotice, Loading, Notice } from "../../components/ui";
import { ROLE_LABELS } from "../../lib/format";
import { AlertList } from "./AlertList";
import { PendingDefaults } from "../default/PendingDefaults";

/** My Work (US-15, FR-305): the caller's role's alerts across the portfolio. */
export function MyWorkPage() {
  const { me, can } = useActingUser();
  const asOf = useQuery({ queryKey: ["as-of"], queryFn: api.asOf });
  const queue = useQuery({
    queryKey: ["work-queue", me?.id],
    queryFn: api.workQueue,
    enabled: can("WORK_QUEUE"),
  });
  if (!me) return null;
  if (can("DEFAULT_DECIDE")) return <PendingDefaults asOf={asOf.data?.as_of} />;
  if (!can("WORK_QUEUE")) {
    return (
      <Notice tone="info" title="No work queue for this role">
        Work queues are for relationship managers, collections and credit officers.
      </Notice>
    );
  }
  if (queue.isPending) return <Loading what="your work" />;
  if (queue.isError) return <ErrorNotice error={queue.error} />;
  const open = queue.data.filter((a) => a.status === "OPEN");
  const snoozed = queue.data.filter((a) => a.status === "SNOOZED");
  return (
    <>
      <div className="page-head">
        <div>
          <h1 className="page-title">My work</h1>
          <p className="lede">
            {open.length} open alert{open.length === 1 ? "" : "s"} for {ROLE_LABELS[me.role]}
            {snoozed.length ? `, ${snoozed.length} snoozed` : ""}
          </p>
          {asOf.data ? <AsOfNote asOf={asOf.data.as_of} /> : null}
        </div>
      </div>
      <section className="panel" aria-labelledby="open-title">
        <div className="panel-head">
          <h2 id="open-title">Open, most severe first</h2>
        </div>
        <AlertList alerts={open} showLoan empty="Nothing needs you today." />
      </section>
      {snoozed.length ? (
        <section className="panel" aria-labelledby="snoozed-title">
          <div className="panel-head">
            <h2 id="snoozed-title">Snoozed</h2>
          </div>
          <AlertList alerts={snoozed} showLoan empty="" />
        </section>
      ) : null}
    </>
  );
}
