"""Per-loan audit timeline and JSON export (US-05, FR-902)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from arial.adapters.db.models import User
from arial.api import views
from arial.api.deps import ContainerDep, SessionDep, require
from arial.api.schemas import AuditEventOut
from arial.application.audit import loan_timeline
from arial.application.loan_service import LoanService
from arial.application.permissions import Action

router = APIRouter(tags=["audit"])
Auditor = Annotated[User, Depends(require(Action.AUDIT_READ))]


def _events(session: SessionDep, c: ContainerDep, loan_id: uuid.UUID) -> list[AuditEventOut]:
    loan = LoanService(session, c.ledger).get(loan_id)
    return [views.audit_event(e) for e in loan_timeline(session, loan.id, [loan.intake_id])]


@router.get("/loans/{loan_id}/audit", response_model=list[AuditEventOut])
def timeline(
    loan_id: uuid.UUID, _: Auditor, session: SessionDep, c: ContainerDep
) -> list[AuditEventOut]:
    return _events(session, c, loan_id)


@router.get("/loans/{loan_id}/audit/export", response_model=list[AuditEventOut])
def export(loan_id: uuid.UUID, _: Auditor, session: SessionDep, c: ContainerDep) -> JSONResponse:
    loan = LoanService(session, c.ledger).get(loan_id)
    events = _events(session, c, loan_id)
    return JSONResponse(
        jsonable_encoder(events),
        headers={"Content-Disposition": f'attachment; filename="audit-{loan.loan_number}.json"'},
    )
