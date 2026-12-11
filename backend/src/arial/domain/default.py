"""Default eligibility, evidence and the notice of default (BR-401, BR-404). Pure.

No agent takes part: the notice is a fixed template filled with computed figures.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal

from arial.domain.factcheck import display_date
from arial.domain.money import money_display
from arial.domain.servicing import Snapshot

FOOTER = "SYNTHETIC TEMPLATE. NOT LEGAL ADVICE. FOR DEMONSTRATION ONLY"
RESERVATION = (
    "Nothing in this notice waives, and the Lender expressly reserves, all of its rights and "
    "remedies under the Note, the Loan Agreement, every guaranty and security document, and "
    "applicable law. Any delay or forbearance by the Lender is not a waiver. Acceptance of any "
    "partial payment does not cure the default unless the Lender agrees in writing."
)


@dataclass(frozen=True)
class Party:
    name: str
    organisation: str | None
    address: str | None
    email: str | None = None

    def to_json(self) -> dict[str, str | None]:
        return {
            "name": self.name,
            "organisation": self.organisation,
            "address": self.address,
            "email": self.email,
        }


@dataclass(frozen=True)
class PastDueLine:
    number: int
    due_date: dt.date
    amount: Decimal  # unpaid part of the scheduled payment


@dataclass(frozen=True)
class Evidence:
    """What the initiator and approver see (US-19, FR-402)."""

    as_of: dt.date
    stage: str
    dpd: int
    lines: tuple[PastDueLine, ...]
    installments_amount: Decimal
    late_charges: Decimal
    total: Decimal
    cure_days: int | None
    default_rate: Decimal | None
    borrower_notice: Party | None
    guarantors: tuple[Party, ...]

    def to_json(self) -> dict[str, object]:
        return {
            "as_of": self.as_of.isoformat(),
            "stage": self.stage,
            "dpd": self.dpd,
            "lines": [
                {
                    "number": x.number,
                    "due_date": x.due_date.isoformat(),
                    "amount": f"{x.amount:.2f}",
                }
                for x in self.lines
            ],
            "installments_amount": f"{self.installments_amount:.2f}",
            "late_charges": f"{self.late_charges:.2f}",
            "total": f"{self.total:.2f}",
            "cure_days": self.cure_days,
            "default_rate": f"{self.default_rate:.2f}" if self.default_rate is not None else None,
            "borrower_notice": self.borrower_notice.to_json() if self.borrower_notice else None,
            "guarantors": [g.to_json() for g in self.guarantors],
        }


def eligibility(stage: str, has_live_case: bool) -> tuple[bool, str]:
    """BR-401: DEFAULT_REVIEW and no pending or approved case. Payment defaults only."""
    if has_live_case:
        return False, "A default case is already pending or approved for this loan."
    if stage != "DEFAULT_REVIEW":
        return (
            False,
            f"Default can be initiated only in DEFAULT_REVIEW (90+ DPD); the loan is {stage}.",
        )
    return True, "Eligible: 90 or more days past due and no open default case."


def evidence(
    snap: Snapshot,
    stage: str,
    cure_days: int | None,
    borrower_notice: Party | None,
    guarantors: tuple[Party, ...],
) -> Evidence:
    return Evidence(
        as_of=snap.as_of,
        stage=stage,
        dpd=snap.dpd,
        lines=tuple(PastDueLine(r.number, r.due_date, r.unpaid) for r in snap.past_due),
        installments_amount=snap.past_due_installments,
        late_charges=snap.fees_unpaid,
        total=snap.total_past_due,
        cure_days=cure_days,
        default_rate=snap.default_rate,
        borrower_notice=borrower_notice,
        guarantors=guarantors,
    )


@dataclass(frozen=True)
class Notice:
    """Every element of BR-404, ready to render."""

    draft: bool
    notice_date: dt.date
    borrower_name: str
    borrower_address: str
    copies: tuple[Party, ...]
    lender_name: str
    lender_address: str
    loan_number: str
    note_date: dt.date | None
    original_principal: Decimal
    lines: tuple[PastDueLine, ...]
    late_charges: Decimal
    total: Decimal
    cure_days: int | None
    default_rate: Decimal | None
    reservation: str
    signer_name: str
    signer_title: str
    footer: str = FOOTER

    def rows(self) -> list[tuple[str, str, str]]:
        """Past-due installments as display strings: number, due date, amount."""
        return [
            (str(x.number), display_date(x.due_date), money_display(x.amount)) for x in self.lines
        ]

    def to_json(self) -> dict[str, object]:
        return {
            "draft": self.draft,
            "notice_date": self.notice_date.isoformat(),
            "borrower_name": self.borrower_name,
            "borrower_address": self.borrower_address,
            "copies": [c.to_json() for c in self.copies],
            "lender_name": self.lender_name,
            "lender_address": self.lender_address,
            "loan_number": self.loan_number,
            "note_date": self.note_date.isoformat() if self.note_date else None,
            "original_principal": f"{self.original_principal:.2f}",
            "lines": [
                {
                    "number": x.number,
                    "due_date": x.due_date.isoformat(),
                    "amount": f"{x.amount:.2f}",
                }
                for x in self.lines
            ],
            "late_charges": f"{self.late_charges:.2f}",
            "total": f"{self.total:.2f}",
            "cure_days": self.cure_days,
            "default_rate": f"{self.default_rate:.2f}" if self.default_rate is not None else None,
            "reservation": self.reservation,
            "signer_name": self.signer_name,
            "signer_title": self.signer_title,
            "footer": self.footer,
        }


def notice(
    ev: Evidence,
    *,
    draft: bool,
    borrower_name: str,
    lender_name: str,
    lender_address: str,
    loan_number: str,
    note_date: dt.date | None,
    original_principal: Decimal,
    signer_name: str,
) -> Notice:
    """BR-404. The notice date is the evidence date (the approval date once approved)."""
    borrower = ev.borrower_notice
    address = (borrower.address if borrower and borrower.address else None) or "Address on file"
    return Notice(
        draft=draft,
        notice_date=ev.as_of,
        borrower_name=borrower_name,
        borrower_address=address,
        copies=ev.guarantors,
        lender_name=lender_name,
        lender_address=lender_address,
        loan_number=loan_number,
        note_date=note_date,
        original_principal=original_principal,
        lines=ev.lines,
        late_charges=ev.late_charges,
        total=ev.total,
        cure_days=ev.cure_days,
        default_rate=ev.default_rate,
        reservation=RESERVATION,
        signer_name=signer_name,
        signer_title="Credit Officer",
    )
