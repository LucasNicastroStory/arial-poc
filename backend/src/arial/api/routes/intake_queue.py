"""Intake queue (US-21, FR-113)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from arial.adapters.db.models import User
from arial.api import views
from arial.api.deps import ContainerDep, IdemDep, RequestIdDep, SessionDep, require
from arial.api.schemas import IntakeOut, QueuePackageOut
from arial.api.services import intake_service
from arial.application.audit import Actor
from arial.application.permissions import Action

router = APIRouter(tags=["intake"])
Reader = Annotated[User, Depends(require(Action.INTAKE_READ))]
Writer = Annotated[User, Depends(require(Action.INTAKE_WRITE))]


@router.get("/intake-queue", response_model=list[QueuePackageOut])
def list_queue(_: Reader, session: SessionDep, c: ContainerDep) -> list[QueuePackageOut]:
    return [views.queue_entry(e) for e in intake_service(session, c).queue()]


@router.post("/intake-queue/{key}/start", response_model=IntakeOut, status_code=201)
def start(
    key: str, user: Writer, session: SessionDep, c: ContainerDep, idem: IdemDep, rid: RequestIdDep
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    intake = svc.start_from_queue(key, Actor.user(user.id))
    response = idem.respond(201, views.intake(svc, intake))
    session.commit()
    return response
