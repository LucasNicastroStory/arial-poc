"""Loan reads for the F1 summary page (US-04). F2 replaces this with the Loan 360 snapshot."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from arial.adapters.db.models import Contact, Document, Loan
from arial.application.errors import NotFound
from arial.application.ports import ServicingLedger
from arial.domain.schedule import ScheduledInstallment, schedule_for
from arial.domain.terms import note_terms_from_fields

CONTACT_ORDER = (
    "BORROWER_PRIMARY",
    "BORROWER_SECONDARY",
    "SIGNER",
    "NOTICE_BORROWER",
    "GUARANTOR",
    "INSURANCE_AGENT",
    "BANK_RM",
    "NOTICE_LENDER",
)


@dataclass(frozen=True)
class LoanSummary:
    loan: Loan
    contacts: list[Contact]
    documents: list[Document]
    ledger_transaction_count: int
    schedule: list[ScheduledInstallment]


class LoanService:
    def __init__(self, session: Session, ledger: ServicingLedger) -> None:
        self.s = session
        self.ledger = ledger

    def list(self) -> list[Loan]:
        return list(self.s.scalars(select(Loan).order_by(Loan.loan_number)))

    def get(self, loan_id: uuid.UUID) -> Loan:
        loan = self.s.get(Loan, loan_id)
        if loan is None:
            raise NotFound("No such loan.")
        return loan

    def summary(self, loan_id: uuid.UUID) -> LoanSummary:
        loan = self.get(loan_id)
        contacts = list(self.s.scalars(select(Contact).where(Contact.loan_id == loan.id)))
        contacts.sort(key=lambda c: (CONTACT_ORDER.index(c.role), c.name or ""))
        documents = list(
            self.s.scalars(
                select(Document).where(Document.loan_id == loan.id).order_by(Document.filename)
            )
        )
        txns = self.ledger.get_transactions(loan.loan_number) if loan.ledger_linked else None
        return LoanSummary(
            loan=loan,
            contacts=contacts,
            documents=documents,
            ledger_transaction_count=len(txns or []),
            schedule=schedule_for(note_terms_from_fields(loan.terms)),
        )
