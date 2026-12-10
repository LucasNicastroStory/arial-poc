"""The as-of date: read by everyone, set by any role in demo mode (FR-005, FR-904)."""

from __future__ import annotations

import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from arial.adapters.db.models import User
from arial.api.deps import ClockDep, RequestIdDep, SessionDep, demo_only, require
from arial.api.schemas import AsOfIn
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
    rid: RequestIdDep,
) -> AsOf:
    set_as_of(session, AuditWriter(session, rid), Actor.user(user.id), body.as_of, clock.today())
    session.commit()
    return AsOf(as_of=body.as_of)
