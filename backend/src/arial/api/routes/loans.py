"""Loans: minimal list and summary with the contractual schedule (US-04, FR-110)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from arial.adapters.db.models import User
from arial.api import views
from arial.api.deps import ContainerDep, SessionDep, require
from arial.api.schemas import LoanListItem, LoanSummaryOut
from arial.application.loan_service import LoanService
from arial.application.permissions import Action
from arial.domain.money import money_str

router = APIRouter(tags=["loans"])
Reader = Annotated[User, Depends(require(Action.LOAN_READ))]


@router.get("/loans", response_model=list[LoanListItem])
def list_loans(_: Reader, session: SessionDep, c: ContainerDep) -> list[LoanListItem]:
    return [
        LoanListItem(
            id=loan.id,
            loan_number=loan.loan_number,
            borrower=loan.borrower_legal_name,
            status="ACTIVE",
            principal=money_str(loan.principal),
            annual_rate=f"{loan.annual_rate.normalize():f}",
            activated_at=loan.activated_at,
            activated_by=loan.activated_by,
        )
        for loan in LoanService(session, c.ledger).list()
    ]


@router.get("/loans/{loan_id}", response_model=LoanSummaryOut)
def get_loan(loan_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep) -> LoanSummaryOut:
    return views.loan_summary(LoanService(session, c.ledger).summary(loan_id))
