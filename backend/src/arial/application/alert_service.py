"""Alerts: evaluate as of D and reconcile (BR-302, BR-303), snooze and dismiss (BR-304), work queue.

Evaluation runs on activation, on an as-of change, at seed time and on request (FR-303).
"""

from __future__ import annotations

import datetime as dt
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import Alert, Communication, Loan
from arial.application.audit import Actor, AuditWriter
from arial.application.errors import Conflict, Forbidden, Invalid, NotFound
from arial.application.loan_service import LoanContext, LoanService
from arial.domain.alerts import (
    DELINQUENCY,
    RULES,
    AlertHit,
    AlertInputs,
    ApprovedCase,
    Promise,
    evaluate,
    sort_key,
)
from arial.domain.stage import case_state

LIVE = ("OPEN", "SNOOZED")
SYSTEM_CLOSED = ("SUPERSEDED", "RESOLVED")
MAX_CRITICAL_SNOOZE_DAYS = 7


def _iso(value: str | None) -> dt.date | None:
    try:
        return dt.date.fromisoformat(value.strip()) if value else None
    except ValueError:
        return None


@dataclass(frozen=True)
class QueueItem:
    alert: Alert
    loan: Loan
    stage: str


class AlertService:
    def __init__(self, session: Session, loans: LoanService) -> None:
        self.s = session
        self.loans = loans

    # ---------------------------------------------------------------- evaluation
    def inputs(self, ctx: LoanContext) -> AlertInputs:
        fields = self.loans.sourced_fields(ctx.loan)
        expiry = next(
            (
                _iso(f.field.value)
                for f in fields
                if f.field.doc_type == "INSURANCE_CERTIFICATE" and f.field.key == "expiry_date"
            ),
            None,
        )
        promises = tuple(
            Promise(str(c.id), c.occurred_on, c.promise_date, Decimal(c.promise_amount))
            for c in self.s.scalars(
                select(Communication).where(
                    Communication.loan_id == ctx.loan.id,
                    Communication.outcome == "PROMISE_TO_PAY",
                    Communication.occurred_on <= ctx.as_of,
                )
            )
            if c.promise_date is not None and c.promise_amount is not None
        )
        approved = next(
            (
                ApprovedCase(
                    str(c.id),
                    c.decided_on,
                    c.notice_sent_on is not None and c.notice_sent_on <= ctx.as_of,
                )
                for c in ctx.cases
                if c.status == "APPROVED" and c.decided_on and c.decided_on <= ctx.as_of
            ),
            None,
        )
        return AlertInputs(
            as_of=ctx.as_of,
            snap=ctx.snap,
            stage=ctx.stage,
            txns=tuple(ctx.txns or ()),
            funding_date=ctx.loan.funding_date,
            activated_on=ctx.loan.activated_on,
            insurance_expiry=expiry,
            case_state=case_state(ctx.case_dates, ctx.as_of),
            approved_case=approved,
            promises=promises,
        )

    def evaluate_loan(
        self,
        loan: Loan,
        actor: Actor | None = None,
        *,
        as_of: dt.date | None = None,
        supersede: Iterable[str] = (),
    ) -> list[Alert]:
        """Reconcile stored alerts with what fires now. Returns the loan's alerts."""
        ctx = self.loans.context(loan, as_of)
        hits = evaluate(self.inputs(ctx))
        return self._reconcile(ctx, hits, actor or Actor.system(), tuple(supersede))

    def evaluate_all(self, actor: Actor | None = None, as_of: dt.date | None = None) -> int:
        day = as_of or self.loans.clock.today()
        count = 0
        for loan in self.loans.all_loans():
            self.evaluate_loan(loan, actor, as_of=day)
            count += 1
        return count

    def _reconcile(
        self, ctx: LoanContext, hits: list[AlertHit], actor: Actor, supersede: tuple[str, ...]
    ) -> list[Alert]:
        audit = AuditWriter(self.s)
        day = ctx.as_of
        existing = {(a.rule, a.anchor): a for a in self._for_loan(ctx.loan.id)}
        fired = {(h.rule, h.anchor) for h in hits}
        top = max((DELINQUENCY.index(h.rule) for h in hits if h.rule in DELINQUENCY), default=-1)

        def record(a: Alert, action: str, before: str | None) -> None:
            audit.record(
                actor,
                action,
                entity="alert",
                entity_id=a.id,
                loan_id=ctx.loan.id,
                before={"status": before} if before else None,
                after={
                    "rule": a.rule,
                    "anchor": a.anchor,
                    "status": a.status,
                    "due": a.due_on.isoformat(),
                    "as_of": day.isoformat(),
                    **({"reason": a.status_reason} if a.status_reason else {}),
                },
            )

        for h in hits:
            a = existing.get((h.rule, h.anchor))
            if a is None:
                a = Alert(
                    id=uuid.uuid4(),
                    loan_id=ctx.loan.id,
                    rule=h.rule,
                    anchor=h.anchor,
                    severity=h.severity,
                    owner_role=h.owner,
                    status="OPEN",
                    due_on=h.due,
                    reason=h.reason,
                    figures=h.figures,
                    opened_on=day,
                )
                self.s.add(a)
                self.s.flush()
                existing[(h.rule, h.anchor)] = a
                record(a, "ALERT_OPENED", None)
                continue
            if a.status in SYSTEM_CLOSED:
                before = a.status
                a.status, a.closed_on, a.status_reason = "OPEN", None, None
                record(a, "ALERT_REOPENED", before)
            elif a.status == "SNOOZED" and a.snoozed_until and day >= a.snoozed_until:
                a.status, a.snoozed_until = "OPEN", None
                record(a, "ALERT_SNOOZE_ENDED", "SNOOZED")
            if a.status in LIVE:
                a.reason, a.figures, a.updated_at = h.reason, h.figures, func.now()

        for key, a in existing.items():
            if a.status not in LIVE:
                continue
            if a.rule in supersede:
                status, why = "SUPERSEDED", "Default approved (BR-405)."
            elif key in fired:
                continue
            elif a.rule in DELINQUENCY and DELINQUENCY.index(a.rule) < top:
                status, why = "SUPERSEDED", "A later delinquency alert opened (BR-303)."
            else:
                status, why = "RESOLVED", f"No longer applies as of {day.isoformat()}."
            before = a.status
            a.status, a.closed_on, a.status_reason, a.updated_at = status, day, why, func.now()
            record(a, f"ALERT_{status}", before)
        self.s.flush()
        return sorted(existing.values(), key=lambda a: sort_key(a.severity, a.due_on))

    # ---------------------------------------------------------------- reads
    def _for_loan(self, loan_id: uuid.UUID) -> list[Alert]:
        return list(self.s.scalars(select(Alert).where(Alert.loan_id == loan_id)))

    def for_loan(self, loan_id: uuid.UUID) -> list[Alert]:
        rows = self._for_loan(loan_id)
        live = sorted(
            (a for a in rows if a.status in LIVE), key=lambda a: sort_key(a.severity, a.due_on)
        )
        closed = sorted(
            (a for a in rows if a.status not in LIVE),
            key=lambda a: a.closed_on or a.opened_on,
            reverse=True,
        )
        return live + closed

    def get(self, alert_id: uuid.UUID) -> Alert:
        alert = self.s.get(Alert, alert_id)
        if alert is None:
            raise NotFound("No such alert.")
        return alert

    def queue(self, role: str, *, include_snoozed: bool = True) -> list[QueueItem]:
        statuses = LIVE if include_snoozed else ("OPEN",)
        rows = self.s.execute(
            select(Alert, Loan)
            .join(Loan, Loan.id == Alert.loan_id)
            .where(Alert.owner_role == role, Alert.status.in_(statuses))
        ).all()
        stages: dict[uuid.UUID, str] = {}
        items = []
        for alert, loan in rows:
            if loan.id not in stages:
                stages[loan.id] = self.loans.context(loan).stage
            items.append(QueueItem(alert, loan, stages[loan.id]))
        items.sort(
            key=lambda i: (i.alert.status != "OPEN", *sort_key(i.alert.severity, i.alert.due_on))
        )
        return items

    # ---------------------------------------------------------------- actions
    def _own(self, alert: Alert, role: str) -> None:
        if alert.owner_role != role:
            raise Forbidden(
                f"Only the alert's owner role ({alert.owner_role}) can snooze or dismiss it."
            )
        if alert.status not in LIVE:
            raise Conflict(f"The alert is {alert.status.lower()}.")

    def snooze(
        self, alert_id: uuid.UUID, until: dt.date, reason: str, actor: Actor, role: str
    ) -> Alert:
        alert = self.get(alert_id)
        self._own(alert, role)
        today = self.loans.clock.today()
        if until <= today:
            raise Invalid("Snooze until a date after the as-of date.")
        if alert.severity == "CRITICAL" and (until - today).days > MAX_CRITICAL_SNOOZE_DAYS:
            raise Invalid("A critical alert can be snoozed for at most 7 days (BR-304).")
        if len(reason.strip()) < 3:
            raise Invalid("Give a reason for snoozing.")
        before = alert.status
        alert.status, alert.snoozed_until, alert.status_reason = "SNOOZED", until, reason.strip()
        alert.updated_at = func.now()
        AuditWriter(self.s).record(
            actor,
            "ALERT_SNOOZED",
            entity="alert",
            entity_id=alert.id,
            loan_id=alert.loan_id,
            before={"status": before},
            after={"status": "SNOOZED", "until": until.isoformat(), "reason": reason.strip()},
        )
        return alert

    def dismiss(self, alert_id: uuid.UUID, reason: str, actor: Actor, role: str) -> Alert:
        alert = self.get(alert_id)
        self._own(alert, role)
        if alert.severity == "CRITICAL":
            raise Invalid("Critical alerts cannot be dismissed (BR-304). Snooze it instead.")
        if len(reason.strip()) < 3:
            raise Invalid("Give a reason for dismissing.")
        before = alert.status
        alert.status, alert.status_reason = "DISMISSED", reason.strip()
        alert.closed_on, alert.updated_at = self.loans.clock.today(), func.now()
        AuditWriter(self.s).record(
            actor,
            "ALERT_DISMISSED",
            entity="alert",
            entity_id=alert.id,
            loan_id=alert.loan_id,
            before={"status": before},
            after={"status": "DISMISSED", "reason": reason.strip()},
        )
        return alert

    def action(
        self,
        alert: Alert,
        actor: Actor,
        *,
        outreach_id: uuid.UUID | None = None,
        communication_id: uuid.UUID | None = None,
    ) -> None:
        if alert.status not in LIVE:
            return
        before = alert.status
        alert.status, alert.actioned_by = "ACTIONED", actor.id
        alert.outreach_id, alert.communication_id = outreach_id, communication_id
        alert.closed_on, alert.updated_at = self.loans.clock.today(), func.now()
        AuditWriter(self.s).record(
            actor,
            "ALERT_ACTIONED",
            entity="alert",
            entity_id=alert.id,
            loan_id=alert.loan_id,
            before={"status": before},
            after={
                "status": "ACTIONED",
                "outreach_id": str(outreach_id) if outreach_id else None,
                "communication_id": str(communication_id) if communication_id else None,
            },
        )


def open_counts(session: Session, loan_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, int]:
    ids = list(loan_ids)
    if not ids:
        return {}
    rows = session.execute(
        select(Alert.loan_id, func.count())
        .where(Alert.loan_id.in_(ids), Alert.status == "OPEN")
        .group_by(Alert.loan_id)
    ).all()
    return {loan_id: int(n) for loan_id, n in rows}


def rule_name(rule: str) -> str:
    return RULES[rule].name


def recommended_action(rule: str) -> str:
    return RULES[rule].action
