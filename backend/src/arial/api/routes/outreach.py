"""Outreach drafts and sending, calls, communications and the timeline (US-14, US-16, US-17)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from arial.adapters.db.models import Communication, Contact, User
from arial.api.deps import ClockDep, ContainerDep, IdemDep, SessionDep, SettingsDep, require
from arial.api.schemas import (
    CallIn,
    CommunicationOut,
    DraftIn,
    OutreachOut,
    OutreachPatch,
    StagePeriodOut,
    TimelineEventOut,
    TimelineOut,
    UnmatchedOut,
)
from arial.api.services import loan_service, outreach_service
from arial.application.audit import Actor
from arial.application.outreach_service import CheckedDraft
from arial.application.permissions import Action
from arial.application.timeline import events, stage_periods
from arial.domain.money import money_str

router = APIRouter(tags=["outreach"])
Reader = Annotated[User, Depends(require(Action.LOAN_READ))]
Sender = Annotated[User, Depends(require(Action.OUTREACH))]


def outreach_out(d: CheckedDraft) -> OutreachOut:
    row = d.outreach
    split = len(row.subject) + 1
    unmatched = [
        UnmatchedOut(
            value=f.raw,
            start=f.start if f.start < split else f.start - split,
            end=f.end if f.start < split else f.end - split,
            field="subject" if f.start < split else "body",
        )
        for f in d.unmatched
    ]
    return OutreachOut(
        id=row.id,
        loan_id=row.loan_id,
        alert_id=row.alert_id,
        alert_rule=d.alert.rule if d.alert else None,
        status=row.status,
        to_name=d.contact.name or d.contact.organisation or "",
        to_address=d.contact.email or "",
        subject=row.subject,
        body=row.body,
        unmatched=unmatched,
        confirmed=list(row.confirmed),
        can_send=row.status == "DRAFT" and not d.unmatched,
        model_id=row.model_id,
        prompt_version=row.prompt_version,
        sent_at=row.sent_at,
        communication_id=row.communication_id,
    )


@router.post("/loans/{loan_id}/outreach/drafts", response_model=OutreachOut, status_code=201)
def draft(
    loan_id: uuid.UUID,
    body: DraftIn,
    user: Sender,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> JSONResponse:
    """AG-04 drafts an email to a loan contact from the facts payload (FR-306)."""
    svc = outreach_service(session, c, clock, settings)
    d = svc.draft(loan_id, body.contact_id, body.alert_id, user)
    out = outreach_out(d)
    session.commit()
    return JSONResponse(out.model_dump(mode="json"), status_code=201)


@router.get("/outreach/{outreach_id}", response_model=OutreachOut)
def get_outreach(
    outreach_id: uuid.UUID,
    _: Sender,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> OutreachOut:
    return outreach_out(outreach_service(session, c, clock, settings).get(outreach_id))


@router.patch("/outreach/{outreach_id}", response_model=OutreachOut)
def edit_outreach(
    outreach_id: uuid.UUID,
    body: OutreachPatch,
    user: Sender,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> OutreachOut:
    """Edit the draft and confirm unmatched values; each confirmation is audited (BR-305)."""
    svc = outreach_service(session, c, clock, settings)
    d = svc.update(
        outreach_id,
        Actor.user(user.id),
        subject=body.subject,
        body=body.body,
        confirm=body.confirm,
    )
    out = outreach_out(d)
    session.commit()
    return out


@router.post("/outreach/{outreach_id}/send", response_model=OutreachOut)
def send(
    outreach_id: uuid.UUID,
    user: Sender,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
    idem: IdemDep,
) -> JSONResponse:
    """Send through the mail port to the local mail catcher (FR-307); the alert is actioned."""
    if replay := idem.replay():
        return replay
    d = outreach_service(session, c, clock, settings).send(outreach_id, user)
    response = idem.respond(200, outreach_out(d))
    session.commit()
    return response


@router.post("/loans/{loan_id}/calls", response_model=CommunicationOut, status_code=201)
def log_call(
    loan_id: uuid.UUID,
    body: CallIn,
    user: Sender,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
    idem: IdemDep,
) -> JSONResponse:
    """Log a call and any promise to pay (US-17, FR-309)."""
    if replay := idem.replay():
        return replay
    svc = outreach_service(session, c, clock, settings)
    comm = svc.log_call(
        loan_id,
        user,
        outcome=body.outcome,
        notes=body.notes,
        contact_id=body.contact_id,
        alert_id=body.alert_id,
        promise_date=body.promise_date,
        promise_amount=body.promise_amount,
    )
    response = idem.respond(201, communication_out(session, comm, {user.id: user.name}))
    session.commit()
    return response


def communication_out(
    session: SessionDep, c: Communication, names: dict[str, str]
) -> CommunicationOut:
    contact = session.get(Contact, c.contact_id) if c.contact_id else None
    return CommunicationOut(
        id=c.id,
        channel=c.channel,
        occurred_on=c.occurred_on,
        by_user=c.by_user,
        by_name=names.get(c.by_user, c.by_user),
        contact_id=c.contact_id,
        contact_name=(contact.name or contact.organisation) if contact else None,
        to_address=c.to_address,
        cc=c.cc,
        subject=c.subject,
        body=c.body,
        outcome=c.outcome,
        notes=c.notes,
        promise_date=c.promise_date,
        promise_amount=money_str(c.promise_amount) if c.promise_amount is not None else None,
        alert_id=c.alert_id,
    )


@router.get("/loans/{loan_id}/communications", response_model=list[CommunicationOut])
def communications(
    loan_id: uuid.UUID,
    _: Reader,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> list[CommunicationOut]:
    """Every email sent and call logged, newest first (FR-308)."""
    loans = loan_service(session, c, clock)
    loan = loans.get(loan_id)
    names = loans.user_names()
    svc = outreach_service(session, c, clock, settings)
    return [communication_out(session, x, names) for x in svc.communications(loan.id)]


@router.get("/loans/{loan_id}/timeline", response_model=TimelineOut)
def timeline(
    loan_id: uuid.UUID,
    _: Reader,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> TimelineOut:
    """Stage periods (BR-301) and key events (US-14)."""
    loans = loan_service(session, c, clock)
    ctx = loans.load(loan_id)
    comms = outreach_service(session, c, clock, settings).communications(ctx.loan.id)
    return TimelineOut(
        as_of=ctx.as_of,
        stage=ctx.stage,
        stages=[
            StagePeriodOut(stage=p.stage, start=p.start, end=p.end) for p in stage_periods(ctx)
        ],
        events=[
            TimelineEventOut(
                date=e.date,
                kind=e.kind,
                title=e.title,
                detail=e.detail,
                ref=e.ref,
            )
            for e in events(ctx, comms, ctx.cases, loans.user_names())
        ],
    )
