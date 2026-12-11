"""Loan timeline (US-14): stage periods from BR-301 plus funding, payments, outreach, defaults."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from arial.adapters.db.models import Communication, DefaultCase
from arial.application.loan_service import LoanContext
from arial.domain.factcheck import display_date
from arial.domain.money import money_display


@dataclass(frozen=True)
class StagePeriod:
    stage: str
    start: dt.date
    end: dt.date | None  # None while current


@dataclass(frozen=True)
class Event:
    date: dt.date
    kind: str  # FUNDED, FIRST_PAYMENT, LATE_PAYMENT, PAST_DUE, EMAIL, CALL, DEFAULT, STAGE
    title: str
    detail: str | None = None
    ref: dict[str, str] = field(default_factory=dict)


CALL_LABELS = {
    "REACHED": "reached",
    "LEFT_VOICEMAIL": "left a voicemail",
    "NO_ANSWER": "no answer",
    "PROMISE_TO_PAY": "promise to pay",
    "DISPUTE": "dispute",
}


def stage_periods(ctx: LoanContext) -> list[StagePeriod]:
    history = ctx.history()
    out = []
    for i, (stage, start) in enumerate(history):
        end = history[i + 1][1] - dt.timedelta(days=1) if i + 1 < len(history) else None
        out.append(StagePeriod(stage, start, end))
    return out


def events(
    ctx: LoanContext, comms: list[Communication], cases: list[DefaultCase], names: dict[str, str]
) -> list[Event]:
    d = ctx.as_of
    out: list[Event] = []
    if ctx.loan.funding_date and ctx.loan.funding_date <= d:
        out.append(
            Event(
                ctx.loan.funding_date,
                "FUNDED",
                "Loan funded",
                f"{money_display(ctx.servicing.principal)} at "
                f"{ctx.servicing.annual_rate.normalize():f}%",
            )
        )
    first = ctx.snap.installments[0]
    if first.paid_date:
        out.append(
            Event(
                first.paid_date,
                "FIRST_PAYMENT",
                "First payment received",
                money_display(first.payment),
            )
        )
    for r in ctx.snap.installments:
        if r.status == "PAID_LATE" and r.paid_date:
            out.append(
                Event(
                    r.paid_date,
                    "LATE_PAYMENT",
                    f"Installment {r.number} paid {r.days_late} days late",
                    f"Due {display_date(r.due_date)}, {money_display(r.payment)}",
                    {"installment": str(r.number)},
                )
            )
        elif r.status in ("PAST_DUE", "PARTIALLY_PAID"):
            out.append(
                Event(
                    r.due_date + dt.timedelta(days=1),
                    "PAST_DUE",
                    f"Installment {r.number} past due",
                    f"{money_display(r.unpaid)} unpaid of {money_display(r.payment)}",
                    {"installment": str(r.number)},
                )
            )
    for c in comms:
        if c.occurred_on > d:
            continue
        who = names.get(c.by_user, c.by_user)
        if c.channel == "EMAIL":
            out.append(
                Event(
                    c.occurred_on,
                    "EMAIL",
                    f"Email: {c.subject or '(no subject)'}",
                    f"Sent by {who}",
                    {"communication_id": str(c.id)},
                )
            )
        else:
            detail = c.notes or ""
            if c.outcome == "PROMISE_TO_PAY" and c.promise_date and c.promise_amount is not None:
                promised = money_display(c.promise_amount)
                detail = f"Promised {promised} by {display_date(c.promise_date)}. {detail}".strip()
            out.append(
                Event(
                    c.occurred_on,
                    "CALL",
                    f"Call by {who}: {CALL_LABELS.get(c.outcome or '', c.outcome or '')}",
                    detail or None,
                    {"communication_id": str(c.id)},
                )
            )
    for case in cases:
        if case.initiated_on <= d:
            out.append(
                Event(
                    case.initiated_on,
                    "DEFAULT",
                    "Default initiated",
                    f"By {names.get(case.initiated_by, case.initiated_by)}",
                    {"case_id": str(case.id)},
                )
            )
        if case.decided_on and case.decided_on <= d and case.status != "PENDING_APPROVAL":
            verb = {"APPROVED": "approved", "REJECTED": "rejected", "WITHDRAWN": "withdrawn"}[
                case.status
            ]
            by = names.get(case.decided_by or "", case.decided_by or "")
            out.append(
                Event(
                    case.decided_on,
                    "DEFAULT",
                    f"Default {verb}",
                    f"By {by}",
                    {"case_id": str(case.id)},
                )
            )
        if case.notice_sent_on and case.notice_sent_on <= d:
            out.append(
                Event(
                    case.notice_sent_on,
                    "DEFAULT",
                    "Notice of default sent",
                    case.notice_method,
                    {"case_id": str(case.id)},
                )
            )
    for p in stage_periods(ctx)[1:]:
        out.append(Event(p.start, "STAGE", f"Stage: {p.stage}", None, {"stage": p.stage}))
    kinds = (
        "STAGE",
        "FUNDED",
        "FIRST_PAYMENT",
        "DEFAULT",
        "PAST_DUE",
        "LATE_PAYMENT",
        "CALL",
        "EMAIL",
    )
    out.sort(key=lambda e: (e.date, -kinds.index(e.kind)), reverse=True)
    return out
