"""Portfolio, Loan 360, schedule, payments, payoff and contacts (FR-201 to FR-212)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import JSONResponse

from arial.adapters.db.models import User
from arial.api import loan_views
from arial.api.deps import (
    ClockDep,
    ContainerDep,
    IdemDep,
    SessionDep,
    require,
)
from arial.api.schemas import (
    BriefOut,
    BriefPointOut,
    ContactIn,
    ContactOut,
    ContactPatch,
    Loan360Out,
    PaymentsOut,
    PayoffOut,
    PortfolioOut,
    ScheduleOut,
)
from arial.api.services import intake_service, loan_service
from arial.application.audit import Actor
from arial.application.brief_service import BriefService
from arial.application.permissions import Action

router = APIRouter(tags=["loans"])
Reader = Annotated[User, Depends(require(Action.LOAN_READ))]
Editor = Annotated[User, Depends(require(Action.CONTACT_EDIT))]


@router.get("/loans", response_model=PortfolioOut)
def portfolio(
    _: Reader,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    stage: Annotated[list[str] | None, Query()] = None,
    rm: str | None = None,
    has_alerts: bool | None = None,
    sort: str = "loan_number",
    order: Annotated[str, Query(pattern="^(asc|desc)$")] = "asc",
) -> PortfolioOut:
    svc = loan_service(session, c, clock)
    rows = svc.portfolio(
        stages=stage or (), rm=rm, has_alerts=has_alerts, sort=sort, descending=order == "desc"
    )
    waiting = sum(1 for e in intake_service(session, c).queue() if e.state == "WAITING")
    return PortfolioOut(
        as_of=clock.today(),
        rows=[loan_views.portfolio_row(r) for r in rows],
        queue_waiting=waiting,
    )


@router.get("/loans/{loan_id}", response_model=Loan360Out)
def loan360(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> Loan360Out:
    svc = loan_service(session, c, clock)
    return loan_views.loan360(svc, svc.load(loan_id))


@router.get("/loans/{loan_id}/schedule", response_model=ScheduleOut)
def schedule(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> ScheduleOut:
    return loan_views.schedule(loan_service(session, c, clock).load(loan_id))


@router.get(
    "/loans/{loan_id}/schedule.csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "The schedule as CSV"}},
)
def schedule_csv(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> Response:
    ctx = loan_service(session, c, clock).load(loan_id)
    name = f"schedule_{ctx.loan.loan_number}_{ctx.as_of.isoformat()}.csv"
    return Response(
        content=loan_views.schedule_csv(ctx),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@router.get("/loans/{loan_id}/payments", response_model=PaymentsOut)
def payments(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> PaymentsOut:
    return loan_views.payments(loan_service(session, c, clock).load(loan_id))


@router.get("/loans/{loan_id}/payoff", response_model=PayoffOut)
def payoff(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> PayoffOut:
    return loan_views.payoff(loan_service(session, c, clock).load(loan_id))


@router.get("/loans/{loan_id}/contacts", response_model=list[ContactOut])
def contacts(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> list[ContactOut]:
    svc = loan_service(session, c, clock)
    return loan_views.contacts(svc, svc.contacts(svc.get(loan_id)))


@router.post("/loans/{loan_id}/contacts", response_model=ContactOut, status_code=201)
def add_contact(
    loan_id: uuid.UUID,
    body: ContactIn,
    user: Editor,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    idem: IdemDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = loan_service(session, c, clock)
    contact = svc.add_contact(loan_id, body.model_dump(), Actor.user(user.id))
    session.flush()
    session.refresh(contact)
    response = idem.respond(201, loan_views.contact(contact, []))
    session.commit()
    return response


@router.patch("/loans/{loan_id}/contacts/{contact_id}", response_model=ContactOut)
def edit_contact(
    loan_id: uuid.UUID,
    contact_id: uuid.UUID,
    body: ContactPatch,
    user: Editor,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
) -> ContactOut:
    svc = loan_service(session, c, clock)
    contact = svc.edit_contact(
        loan_id, contact_id, body.model_dump(exclude_unset=True), Actor.user(user.id)
    )
    out = loan_views.contacts(svc, [contact])[0]
    session.commit()
    return out


@router.get("/loans/{loan_id}/brief", response_model=BriefOut)
def brief(
    loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep, clock: ClockDep
) -> BriefOut:
    """AG-03 brief from the facts payload; regenerated when the facts change (FR-210)."""
    result = BriefService(session, loan_service(session, c, clock), c.writer).get(loan_id)
    if result.created:
        session.commit()
    session.refresh(result.row)
    row = result.row
    return BriefOut(
        as_of=row.as_of,
        points=[BriefPointOut.model_validate(p) for p in row.points],
        model_id=row.model_id,
        prompt_version=row.prompt_version,
        generated_at=row.created_at,
        dropped=len(row.dropped),
    )
