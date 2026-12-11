"""Intakes: upload, submit, review, activate, decline (US-01 to US-04, FR-101 to FR-111, FR-114)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from fastapi.responses import JSONResponse

from arial.adapters.db.models import User
from arial.api import loan_views, views
from arial.api.deps import (
    ClockDep,
    ContainerDep,
    EngineDep,
    IdemDep,
    RequestIdDep,
    SessionDep,
    require,
)
from arial.api.schemas import (
    DeclineIn,
    DocTypeIn,
    DocumentOut,
    FieldOut,
    IntakeOut,
    Loan360Out,
    ResolutionIn,
)
from arial.api.services import intake_service, loan_service, run_processing
from arial.application.alert_service import AlertService
from arial.application.audit import Actor
from arial.application.errors import Invalid
from arial.application.permissions import Action

router = APIRouter(tags=["intake"])
Reader = Annotated[User, Depends(require(Action.INTAKE_READ))]
Writer = Annotated[User, Depends(require(Action.INTAKE_WRITE))]
MAX_UPLOAD = 25 * 1024 * 1024


@router.post("/intakes", response_model=IntakeOut, status_code=201)
def create(
    user: Writer, session: SessionDep, c: ContainerDep, idem: IdemDep, rid: RequestIdDep
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    intake = svc.create(Actor.user(user.id))
    response = idem.respond(201, views.intake(svc, intake))
    session.commit()
    return response


@router.get("/intakes/{intake_id}", response_model=IntakeOut)
def get(intake_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep) -> IntakeOut:
    svc = intake_service(session, c)
    return views.intake(svc, svc.get(intake_id))


@router.post("/intakes/{intake_id}/documents", response_model=DocumentOut, status_code=201)
async def upload(
    intake_id: uuid.UUID,
    user: Writer,
    session: SessionDep,
    c: ContainerDep,
    idem: IdemDep,
    rid: RequestIdDep,
    file: Annotated[UploadFile, File()],
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise Invalid(f"{file.filename}: over 25 MB.")
    svc = intake_service(session, c, rid)
    doc = svc.upload(intake_id, file.filename or "document.pdf", data, Actor.user(user.id))
    response = idem.respond(201, views.document(doc))
    session.commit()
    return response


@router.post("/intakes/{intake_id}/submit", response_model=IntakeOut, status_code=202)
def submit(
    intake_id: uuid.UUID,
    user: Writer,
    session: SessionDep,
    engine: EngineDep,
    c: ContainerDep,
    idem: IdemDep,
    rid: RequestIdDep,
    background: BackgroundTasks,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    intake = svc.submit(intake_id, Actor.user(user.id))
    response = idem.respond(202, views.intake(svc, intake))
    session.commit()
    background.add_task(run_processing, engine, c, intake_id, user.id)
    return response


@router.post("/intakes/{intake_id}/retry", response_model=IntakeOut, status_code=202)
def retry(
    intake_id: uuid.UUID,
    user: Writer,
    session: SessionDep,
    engine: EngineDep,
    c: ContainerDep,
    idem: IdemDep,
    rid: RequestIdDep,
    background: BackgroundTasks,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    intake = svc.retry(intake_id, Actor.user(user.id))
    response = idem.respond(202, views.intake(svc, intake))
    session.commit()
    background.add_task(run_processing, engine, c, intake_id, user.id)
    return response


@router.post("/intakes/{intake_id}/late-files", response_model=IntakeOut, status_code=201)
def late_files(
    intake_id: uuid.UUID,
    user: Writer,
    session: SessionDep,
    c: ContainerDep,
    idem: IdemDep,
    rid: RequestIdDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    svc.add_late_files(intake_id, Actor.user(user.id))
    response = idem.respond(201, views.intake(svc, svc.get(intake_id)))
    session.commit()
    return response


@router.patch("/intakes/{intake_id}/documents/{document_id}", response_model=IntakeOut)
def confirm_type(
    intake_id: uuid.UUID,
    document_id: uuid.UUID,
    body: DocTypeIn,
    user: Writer,
    session: SessionDep,
    engine: EngineDep,
    c: ContainerDep,
    rid: RequestIdDep,
    background: BackgroundTasks,
) -> IntakeOut:
    svc = intake_service(session, c, rid)
    svc.confirm_type(intake_id, document_id, body.doc_type, Actor.user(user.id))
    intake = svc.get(intake_id)
    out = views.intake(svc, intake)
    session.commit()
    if intake.status == "CLASSIFYING":
        background.add_task(run_processing, engine, c, intake_id, user.id)
    return out


@router.get("/intakes/{intake_id}/fields", response_model=list[FieldOut])
def list_fields(
    intake_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep
) -> list[FieldOut]:
    svc = intake_service(session, c)
    svc.get(intake_id)
    return views.fields(svc, intake_id)


@router.post("/intakes/{intake_id}/flags/{flag_id}/resolve", response_model=list[FieldOut])
def resolve(
    intake_id: uuid.UUID,
    flag_id: uuid.UUID,
    body: ResolutionIn,
    user: Writer,
    session: SessionDep,
    c: ContainerDep,
    idem: IdemDep,
    rid: RequestIdDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    svc.resolve_flag(
        intake_id, flag_id, body.action, Actor.user(user.id), value=body.value, reason=body.reason
    )
    response = idem.respond(200, views.fields(svc, intake_id))
    session.commit()
    return response


@router.post("/intakes/{intake_id}/activate", response_model=Loan360Out, status_code=201)
def activate(
    intake_id: uuid.UUID,
    user: Writer,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    idem: IdemDep,
    rid: RequestIdDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    loan = svc.activate(intake_id, Actor.user(user.id))
    loan.activated_on = clock.today()  # the business date of activation (AL-01)
    session.flush()
    loans = loan_service(session, c, clock)
    AlertService(session, loans).evaluate_loan(loan)  # FR-303: on activation
    response = idem.respond(201, loan_views.loan360(loans, loans.context(loan)))
    session.commit()
    return response


@router.post("/intakes/{intake_id}/decline", response_model=IntakeOut)
def decline(
    intake_id: uuid.UUID,
    body: DeclineIn,
    user: Writer,
    session: SessionDep,
    c: ContainerDep,
    idem: IdemDep,
    rid: RequestIdDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = intake_service(session, c, rid)
    intake = svc.decline(intake_id, body.reason, Actor.user(user.id))
    response = idem.respond(200, views.intake(svc, intake))
    session.commit()
    return response
