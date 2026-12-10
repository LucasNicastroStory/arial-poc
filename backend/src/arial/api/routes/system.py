"""The as-of date: read by everyone, set by any role in demo mode (FR-005, FR-904)."""

from __future__ import annotations

import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from arial.adapters.db.models import User
from arial.api.deps import ClockDep, ContainerDep, RequestIdDep, SessionDep, demo_only, require
from arial.api.schemas import AsOfIn
from arial.api.services import alert_service
from arial.application.audit import Actor, AuditWriter
from arial.application.permissions import Action
from arial.application.system_service import set_as_of

router = APIRouter(tags=["system"])


class AsOf(BaseModel):
    as_of: dt.date


@router.get("/system/as-of", response_model=AsOf)
def as_of(clock: ClockDep) -> AsOf:
    return AsOf(as_of=clock.today())


@router.put("/system/as-of", response_model=AsOf, dependencies=[Depends(demo_only)])
def put_as_of(
    body: AsOfIn,
    user: Annotated[User, Depends(require(Action.AS_OF_WRITE))],
    session: SessionDep,
    clock: ClockDep,
    c: ContainerDep,
    rid: RequestIdDep,
) -> AsOf:
    set_as_of(session, AuditWriter(session, rid), Actor.user(user.id), body.as_of, clock.today())
    session.commit()
    alert_service(session, c, clock).evaluate_all(as_of=body.as_of)  # FR-303: on as-of change
    session.commit()
    return AsOf(as_of=body.as_of)
