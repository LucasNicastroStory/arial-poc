"""Alerts, work queue, snooze and dismiss (US-15, US-18, FR-303 to FR-305, FR-310)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from arial.adapters.db.models import Alert, User
from arial.api.deps import ClockDep, ContainerDep, SessionDep, require
from arial.api.schemas import AlertOut, DismissIn, EvaluateOut, SnoozeIn
from arial.api.services import alert_service
from arial.application.alert_service import recommended_action, rule_name
from arial.application.audit import Actor
from arial.application.loan_service import get_loan
from arial.application.permissions import Action

router = APIRouter(tags=["alerts"])
Reader = Annotated[User, Depends(require(Action.LOAN_READ))]
Worker = Annotated[User, Depends(require(Action.WORK_QUEUE))]
Owner = Annotated[User, Depends(require(Action.ALERT_ACT))]
Evaluator = Annotated[User, Depends(require(Action.ALERT_EVALUATE))]


def alert_out(a: Alert, loan_number: str, borrower: str, stage: str | None = None) -> AlertOut:
    return AlertOut(
        id=a.id,
        loan_id=a.loan_id,
        loan_number=loan_number,
        borrower=borrower,
        rule=a.rule,
        name=rule_name(a.rule),
        anchor=a.anchor,
        severity=a.severity,
        owner_role=a.owner_role,
        status=a.status,
        due_on=a.due_on,
        reason=a.reason,
        figures={k: str(v) for k, v in (a.figures or {}).items()},
        recommended_action=recommended_action(a.rule),
        opened_on=a.opened_on,
        closed_on=a.closed_on,
        snoozed_until=a.snoozed_until,
        status_reason=a.status_reason,
        actioned_by=a.actioned_by,
        outreach_id=a.outreach_id,
        communication_id=a.communication_id,
        stage=stage,
    )


@router.get("/alerts", response_model=list[AlertOut])
def work_queue(
    user: Worker,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    include_snoozed: Annotated[bool, Query()] = True,
) -> list[AlertOut]:
    """The caller's role's open (and snoozed) alerts, severity then due date (FR-305)."""
    items = alert_service(session, c, clock).queue(user.role, include_snoozed=include_snoozed)
    return [
        alert_out(i.alert, i.loan.loan_number, i.loan.borrower_legal_name, i.stage) for i in items
    ]


@router.get("/loans/{loan_id}/alerts", response_model=list[AlertOut])
def loan_alerts(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> list[AlertOut]:
    loan = get_loan(session, loan_id)
    return [
        alert_out(a, loan.loan_number, loan.borrower_legal_name)
        for a in alert_service(session, c, clock).for_loan(loan.id)
    ]


@router.post("/alerts/evaluate", response_model=EvaluateOut)
def evaluate(_: Evaluator, session: SessionDep, c: ContainerDep, clock: ClockDep) -> EvaluateOut:
    """Re-evaluate every loan as of the current as-of date (FR-303: on request)."""
    n = alert_service(session, c, clock).evaluate_all()
    session.commit()
    return EvaluateOut(as_of=clock.today(), loans=n)


@router.post("/alerts/{alert_id}/snooze", response_model=AlertOut)
def snooze(
    alert_id: uuid.UUID,
    body: SnoozeIn,
    user: Owner,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
) -> AlertOut:
    svc = alert_service(session, c, clock)
    a = svc.snooze(alert_id, body.until, body.reason, Actor.user(user.id), user.role)
    loan = get_loan(session, a.loan_id)
    out = alert_out(a, loan.loan_number, loan.borrower_legal_name)
    session.commit()
    return out


@router.post("/alerts/{alert_id}/dismiss", response_model=AlertOut)
def dismiss(
    alert_id: uuid.UUID,
    body: DismissIn,
    user: Owner,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
) -> AlertOut:
    svc = alert_service(session, c, clock)
    a = svc.dismiss(alert_id, body.reason, Actor.user(user.id), user.role)
    loan = get_loan(session, a.loan_id)
    out = alert_out(a, loan.loan_number, loan.borrower_legal_name)
    session.commit()
    return out
