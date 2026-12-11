"""Default cases: preview, initiate, withdraw, decide, mark the notice sent (FR-401 to FR-408)."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from arial.adapters.db.models import DefaultCase, Loan, User
from arial.api.deps import ClockDep, ContainerDep, IdemDep, SessionDep, SettingsDep, require
from arial.api.schemas import (
    DecisionIn,
    DefaultCaseOut,
    DefaultCaseSummary,
    DefaultPreviewOut,
    EvidenceOut,
    InitiateIn,
    NoticeOut,
    NoticeSentIn,
    WithdrawIn,
)
from arial.api.services import default_service, loan_service
from arial.application.default_service import DefaultService
from arial.application.permissions import Action
from arial.domain.default import Evidence, Notice

router = APIRouter(tags=["default cases"])
Reader = Annotated[User, Depends(require(Action.LOAN_READ))]
Initiator = Annotated[User, Depends(require(Action.DEFAULT_INITIATE))]
Approver = Annotated[User, Depends(require(Action.DEFAULT_DECIDE))]


def _evidence(ev: Evidence) -> EvidenceOut:
    return EvidenceOut.model_validate(ev.to_json())


def _notice(n: Notice) -> NoticeOut:
    return NoticeOut.model_validate(n.to_json())


def summary(
    case: DefaultCase, loan: Loan, names: dict[str, str], extra: dict[str, Any] | None = None
) -> dict[str, Any]:
    ev = case.evidence or {}
    return {
        "id": case.id,
        "loan_id": loan.id,
        "loan_number": loan.loan_number,
        "borrower": loan.borrower_legal_name,
        "status": case.status,
        "reason": case.reason,
        "initiated_by": case.initiated_by,
        "initiated_by_name": names.get(case.initiated_by, case.initiated_by),
        "initiated_on": case.initiated_on,
        "decided_by": case.decided_by,
        "decided_by_name": names.get(case.decided_by, case.decided_by) if case.decided_by else None,
        "decided_on": case.decided_on,
        "decision_reason": case.decision_reason,
        "notice_sent_on": case.notice_sent_on,
        "notice_method": case.notice_method,
        "notice_document_id": case.notice_document_id,
        "dpd": ev.get("dpd"),
        "total_past_due": ev.get("total"),
        **(extra or {}),
    }


def case_out(svc: DefaultService, case_id: uuid.UUID) -> DefaultCaseOut:
    v = svc.view(case_id)
    names = svc.loans.user_names()
    return DefaultCaseOut.model_validate(
        summary(
            v.case,
            v.loan,
            names,
            {
                "stage": v.stage,
                "evidence_at_initiation": (
                    EvidenceOut.model_validate(v.case.evidence) if v.case.evidence else None
                ),
                "evidence_now": _evidence(v.current),
                "notice": _notice(v.notice),
            },
        )
    )


@router.get("/loans/{loan_id}/default-cases/preview", response_model=DefaultPreviewOut)
def preview(
    loan_id: uuid.UUID,
    _: Reader,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> DefaultPreviewOut:
    """Eligibility (BR-401), the pre-filled evidence (FR-402) and the draft notice (FR-403)."""
    svc = default_service(session, c, clock, settings)
    p = svc.preview(loan_id)
    names = svc.loans.user_names()
    return DefaultPreviewOut(
        loan_id=p.ctx.loan.id,
        eligible=p.eligible,
        why=p.why,
        stage=p.ctx.stage,
        evidence=_evidence(p.evidence),
        notice=_notice(p.notice),
        cases=[
            DefaultCaseSummary.model_validate(summary(x, p.ctx.loan, names))
            for x in svc.for_loan(p.ctx.loan.id)
        ],
    )


@router.post("/loans/{loan_id}/default-cases", response_model=DefaultCaseOut, status_code=201)
def initiate(
    loan_id: uuid.UUID,
    body: InitiateIn,
    user: Initiator,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
    idem: IdemDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = default_service(session, c, clock, settings)
    case = svc.initiate(loan_id, body.reason, user)
    response = idem.respond(201, case_out(svc, case.id))
    session.commit()
    return response


@router.get("/default-cases", response_model=list[DefaultCaseSummary])
def list_cases(
    _: Reader,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
    status: Annotated[list[str] | None, Query()] = None,
) -> list[DefaultCaseSummary]:
    """Default cases, oldest first; the credit officer's queue is `status=PENDING_APPROVAL`."""
    svc = default_service(session, c, clock, settings)
    names = loan_service(session, c, clock).user_names()
    return [
        DefaultCaseSummary.model_validate(summary(case, loan, names))
        for case, loan in svc.list_cases(tuple(status or ()))
    ]


@router.get("/default-cases/{case_id}", response_model=DefaultCaseOut)
def get_case(
    case_id: uuid.UUID,
    _: Reader,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> DefaultCaseOut:
    return case_out(default_service(session, c, clock, settings), case_id)


@router.post("/default-cases/{case_id}/withdraw", response_model=DefaultCaseOut)
def withdraw(
    case_id: uuid.UUID,
    body: WithdrawIn,
    user: Initiator,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
    idem: IdemDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = default_service(session, c, clock, settings)
    svc.withdraw(case_id, body.reason, user)
    response = idem.respond(200, case_out(svc, case_id))
    session.commit()
    return response


@router.post("/default-cases/{case_id}/decision", response_model=DefaultCaseOut)
def decide(
    case_id: uuid.UUID,
    body: DecisionIn,
    user: Approver,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
    idem: IdemDep,
) -> JSONResponse:
    """Maker-checker (BR-402): a credit officer who did not initiate the case."""
    if replay := idem.replay():
        return replay
    svc = default_service(session, c, clock, settings)
    svc.decide(case_id, body.decision, body.reason, user)
    response = idem.respond(200, case_out(svc, case_id))
    session.commit()
    return response


@router.post("/default-cases/{case_id}/notice-sent", response_model=DefaultCaseOut)
def notice_sent(
    case_id: uuid.UUID,
    body: NoticeSentIn,
    user: Initiator,
    session: SessionDep,
    c: ContainerDep,
    clock: ClockDep,
    settings: SettingsDep,
    idem: IdemDep,
) -> JSONResponse:
    if replay := idem.replay():
        return replay
    svc = default_service(session, c, clock, settings)
    svc.mark_sent(case_id, body.method, body.sent_on, user)
    response = idem.respond(200, case_out(svc, case_id))
    session.commit()
    return response
