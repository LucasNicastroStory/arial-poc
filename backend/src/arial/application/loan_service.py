"""Loan reads for the portfolio and Loan 360 (FR-201 to FR-212), and contact edits (FR-204).

Every figure is computed on read from the loan's terms, the servicing ledger and the as-of date
(Constitution II and III). Nothing computed is stored.
"""

from __future__ import annotations

import datetime as dt
import uuid
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import (
    Communication,
    Contact,
    DefaultCase,
    Document,
    ExtractedField,
    Loan,
    User,
)
from arial.agents.field_specs import FIELD_SPECS
from arial.application.audit import Actor, AuditWriter
from arial.application.errors import Invalid, NotFound
from arial.application.ports import Clock, ServicingLedger
from arial.domain.schedule import ScheduledInstallment, schedule_for
from arial.domain.servicing import ServicingTerms, Snapshot, Txn, snapshot
from arial.domain.stage import STAGES, CaseDates, case_state, stage_history, stage_of
from arial.domain.terms import NoteTerms, note_terms_from_fields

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
CONTACT_FIELDS = ("role", "name", "organisation", "title", "email", "phone", "address")

# Loan 360 panels (US-07): (panel id, title, [(document type, field key or "*")]).
PANELS: tuple[tuple[str, str, tuple[tuple[str, str], ...]], ...] = (
    ("terms", "Terms", (("PROMISSORY_NOTE", "*"),)),
    (
        "borrower",
        "Borrower",
        (
            ("LOAN_APPLICATION", "borrower_name"),
            ("LOAN_APPLICATION", "trade_name"),
            ("LOAN_APPLICATION", "tax_id"),
            ("LOAN_APPLICATION", "entity_type"),
            ("LOAN_APPLICATION", "industry_code"),
            ("LOAN_APPLICATION", "business_address"),
        ),
    ),
    (
        "collateral",
        "Collateral",
        (
            ("LOAN_AGREEMENT", "collateral_summary"),
            ("SECURITY_AGREEMENT", "collateral_description"),
            ("SECURITY_AGREEMENT", "ucc_filing"),
        ),
    ),
    ("guarantors", "Guarantors", (("LOAN_AGREEMENT", "guarantors_named"), ("GUARANTY", "*"))),
    (
        "insurance",
        "Insurance",
        (("INSURANCE_CERTIFICATE", "*"), ("LOAN_AGREEMENT", "insurance_requirements")),
    ),
    (
        "covenants",
        "Covenants and reporting",
        (("LOAN_AGREEMENT", "covenants"), ("LOAN_AGREEMENT", "reporting_requirements")),
    ),
    ("prepayment", "Prepayment", (("PROMISSORY_NOTE", "prepayment_terms"),)),
    (
        "default",
        "Default rate and events of default",
        (
            ("PROMISSORY_NOTE", "default_rate_increment"),
            ("LOAN_AGREEMENT", "events_of_default"),
            ("LOAN_AGREEMENT", "cure_days"),
        ),
    ),
    (
        "agreement",
        "Agreement and notices",
        (
            ("LOAN_AGREEMENT", "agreement_date"),
            ("LOAN_AGREEMENT", "loan_amount"),
            ("LOAN_AGREEMENT", "notice_borrower"),
            ("LOAN_AGREEMENT", "notice_borrower_email"),
            ("LOAN_AGREEMENT", "notice_lender"),
            ("LOAN_AGREEMENT", "governing_law"),
        ),
    ),
    ("closing", "Closing", (("CLOSING_STATEMENT", "*"),)),
)


@dataclass(frozen=True)
class SourcedField:
    field: ExtractedField
    document: Document


@dataclass(frozen=True)
class Panel:
    id: str
    title: str
    items: list[SourcedField]


@dataclass(frozen=True)
class LoanContext:
    """One loan with everything computed as of D."""

    loan: Loan
    note: NoteTerms
    schedule: list[ScheduledInstallment]
    servicing: ServicingTerms
    txns: list[Txn] | None
    cases: list[DefaultCase]
    case_dates: list[CaseDates]
    snap: Snapshot
    stage: str
    as_of: dt.date

    def history(self) -> list[tuple[str, dt.date]]:
        return stage_history(self.schedule, self.txns, self.servicing, self.case_dates, self.as_of)


@dataclass(frozen=True)
class PortfolioRow:
    ctx: LoanContext
    rm_name: str | None
    open_alerts: int


SORT_KEYS: dict[str, Callable[[PortfolioRow], Any]] = {
    "borrower": lambda r: r.ctx.loan.borrower_legal_name.lower(),
    "loan_number": lambda r: r.ctx.loan.loan_number,
    "outstanding": lambda r: r.ctx.snap.outstanding,
    "stage": lambda r: STAGES.index(r.ctx.stage),
    "dpd": lambda r: r.ctx.snap.dpd,
    "open_alerts": lambda r: r.open_alerts,
    "next_due": lambda r: r.ctx.snap.next.due_date if r.ctx.snap.next else dt.date.max,
    "rm": lambda r: (r.rm_name or "").lower(),
}

AlertCounter = Callable[[Sequence[uuid.UUID]], dict[uuid.UUID, int]]


def _no_alerts(_: Sequence[uuid.UUID]) -> dict[uuid.UUID, int]:
    return {}


def get_loan(session: Session, loan_id: uuid.UUID) -> Loan:
    loan = session.get(Loan, loan_id)
    if loan is None:
        raise NotFound("No such loan.")
    return loan


def case_dates(cases: Iterable[DefaultCase]) -> list[CaseDates]:
    out = []
    for c in cases:
        approved = c.decided_on if c.status == "APPROVED" else None
        closed = c.decided_on if c.status in ("REJECTED", "WITHDRAWN") else None
        out.append(CaseDates(initiated=c.initiated_on, approved=approved, closed=closed))
    return out


def to_txns(rows: Iterable[Any]) -> list[Txn]:
    return [
        Txn(
            id=r.transaction_id,
            effective_date=r.effective_date,
            type=r.type,
            amount=Decimal(str(r.amount)),
            installment=r.installment_number,
        )
        for r in rows
    ]


class LoanService:
    def __init__(
        self,
        session: Session,
        ledger: ServicingLedger,
        clock: Clock,
        open_alerts: AlertCounter = _no_alerts,
    ) -> None:
        self.s = session
        self.ledger = ledger
        self.clock = clock
        self.open_alerts = open_alerts

    # ---------------------------------------------------------------- reads
    def all_loans(self) -> list[Loan]:
        return list(self.s.scalars(select(Loan).order_by(Loan.loan_number)))

    def get(self, loan_id: uuid.UUID) -> Loan:
        return get_loan(self.s, loan_id)

    def context(self, loan: Loan, as_of: dt.date | None = None) -> LoanContext:
        day = as_of or self.clock.today()
        note = note_terms_from_fields(loan.terms)
        schedule = schedule_for(note)
        servicing = ServicingTerms(
            principal=note.principal,
            annual_rate=note.annual_rate,
            grace_days=note.grace_days or 0,
            late_charge_pct=note.late_charge_pct or Decimal(0),
            maturity_date=note.maturity_date,
            funding_date=loan.funding_date or note.note_date,
            default_rate_increment=note.default_rate_increment,
            balloon=note.installments < note.amort_months,
        )
        raw = self.ledger.get_transactions(loan.loan_number) if loan.ledger_linked else None
        txns = to_txns(raw) if raw is not None else None
        cases = list(
            self.s.scalars(
                select(DefaultCase)
                .where(DefaultCase.loan_id == loan.id)
                .order_by(DefaultCase.created_at)
            )
        )
        dates = case_dates(cases)
        snap = snapshot(schedule, txns, servicing, day)
        return LoanContext(
            loan=loan,
            note=note,
            schedule=schedule,
            servicing=servicing,
            txns=txns,
            cases=cases,
            case_dates=dates,
            snap=snap,
            stage=stage_of(snap, case_state(dates, day)),
            as_of=day,
        )

    def load(self, loan_id: uuid.UUID) -> LoanContext:
        return self.context(self.get(loan_id))

    def user_names(self) -> dict[str, str]:
        return {u.id: u.name for u in self.s.scalars(select(User))}

    def portfolio(
        self,
        *,
        stages: Sequence[str] = (),
        rm: str | None = None,
        has_alerts: bool | None = None,
        sort: str = "loan_number",
        descending: bool = False,
    ) -> list[PortfolioRow]:
        if sort not in SORT_KEYS:
            raise Invalid(f"Cannot sort by {sort}. Use one of: {', '.join(SORT_KEYS)}.")
        unknown = set(stages) - set(STAGES)
        if unknown:
            raise Invalid(f"Unknown stage: {', '.join(sorted(unknown))}.")
        as_of = self.clock.today()
        names = self.user_names()
        loans = self.all_loans()
        counts = self.open_alerts([x.id for x in loans])
        rows = [
            PortfolioRow(self.context(x, as_of), names.get(x.rm_user_id or ""), counts.get(x.id, 0))
            for x in loans
        ]
        if stages:
            rows = [r for r in rows if r.ctx.stage in stages]
        if rm:
            rows = [r for r in rows if r.ctx.loan.rm_user_id == rm]
        if has_alerts is not None:
            rows = [r for r in rows if (r.open_alerts > 0) == has_alerts]
        rows.sort(key=SORT_KEYS[sort], reverse=descending)
        return rows

    def documents(self, loan: Loan) -> list[Document]:
        return list(
            self.s.scalars(
                select(Document).where(Document.loan_id == loan.id).order_by(Document.filename)
            )
        )

    def sourced_fields(self, loan: Loan) -> list[SourcedField]:
        rows = self.s.execute(
            select(ExtractedField, Document)
            .join(Document, Document.id == ExtractedField.document_id)
            .where(Document.loan_id == loan.id)
        ).all()
        return [SourcedField(f, d) for f, d in rows]

    def panels(self, loan: Loan) -> list[Panel]:
        """Every extracted term with its source document and page (FR-203), grouped (US-07)."""
        fields = self.sourced_fields(loan)
        order = {f.field.id: i for i, f in enumerate(fields)}
        position = {
            (doc_type, spec.key): i
            for doc_type, specs in FIELD_SPECS.items()
            for i, spec in enumerate(specs)
        }
        out: list[Panel] = []
        for panel_id, title, wanted in PANELS:
            items: list[SourcedField] = []
            for doc_type, key in wanted:
                matches = [
                    f
                    for f in fields
                    if f.field.doc_type == doc_type and (key == "*" or f.field.key == key)
                ]
                matches.sort(
                    key=lambda f: (
                        f.document.filename,
                        position.get((f.field.doc_type, f.field.key), 99),
                        order[f.field.id],
                    )
                )
                items.extend(m for m in matches if m not in items)
            if items:
                out.append(Panel(panel_id, title, items))
        return out

    def last_contact(self, loan: Loan) -> dt.date | None:
        """Date of the latest email or call on or before D (US-07)."""
        day: dt.date | None = self.s.scalar(
            select(func.max(Communication.occurred_on)).where(
                Communication.loan_id == loan.id,
                Communication.occurred_on <= self.clock.today(),
            )
        )
        return day

    # ---------------------------------------------------------------- contacts
    def contacts(self, loan: Loan) -> list[Contact]:
        rows = list(self.s.scalars(select(Contact).where(Contact.loan_id == loan.id)))
        rows.sort(key=lambda c: (CONTACT_ORDER.index(c.role), c.name or c.organisation or ""))
        return rows

    def contact_sources(self, contacts: Iterable[Contact]) -> dict[uuid.UUID, list[SourcedField]]:
        ids = {fid for c in contacts for fid in c.source_field_ids}
        if not ids:
            return {}
        rows = self.s.execute(
            select(ExtractedField, Document)
            .join(Document, Document.id == ExtractedField.document_id)
            .where(ExtractedField.id.in_(ids))
        ).all()
        by_id = {f.id: SourcedField(f, d) for f, d in rows}
        return {c.id: [by_id[fid] for fid in c.source_field_ids if fid in by_id] for c in contacts}

    def add_contact(self, loan_id: uuid.UUID, values: dict[str, Any], actor: Actor) -> Contact:
        loan = self.get(loan_id)
        clean = _contact_values(values, require_role=True)
        contact = Contact(loan_id=loan.id, origin="USER", source_field_ids=[], **clean)
        contact.updated_by = actor.id
        contact.updated_at = func.now()
        self.s.add(contact)
        self.s.flush()
        AuditWriter(self.s).record(
            actor,
            "CONTACT_ADDED",
            entity="contact",
            entity_id=contact.id,
            loan_id=loan.id,
            after=clean,
        )
        return contact

    def edit_contact(
        self, loan_id: uuid.UUID, contact_id: uuid.UUID, values: dict[str, Any], actor: Actor
    ) -> Contact:
        loan = self.get(loan_id)
        contact = self.s.get(Contact, contact_id, with_for_update=True)
        if contact is None or contact.loan_id != loan.id:
            raise NotFound("No such contact on this loan.")
        clean = _contact_values(values, require_role=False)
        before = {k: getattr(contact, k) for k in CONTACT_FIELDS}
        changed = {k: v for k, v in clean.items() if before[k] != v}
        if not changed:
            return contact
        merged = {**before, **changed}
        if not (merged["name"] or merged["organisation"]):
            raise Invalid("A contact needs a name or an organisation.")
        if contact.origin == "EXTRACTED" and contact.original is None:
            contact.original = before  # the extracted values, kept for good (US-08)
        for k, v in changed.items():
            setattr(contact, k, v)
        contact.updated_by = actor.id
        contact.updated_at = func.now()
        AuditWriter(self.s).record(
            actor,
            "CONTACT_UPDATED",
            entity="contact",
            entity_id=contact.id,
            loan_id=loan.id,
            before={k: before[k] for k in changed},
            after=changed,
        )
        self.s.flush()
        self.s.refresh(contact)
        return contact


def _contact_values(values: dict[str, Any], *, require_role: bool) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key in CONTACT_FIELDS:
        if key not in values:
            continue
        v = values[key]
        if isinstance(v, str):
            v = v.strip() or None
        clean[key] = v
    role = clean.get("role")
    if (require_role or "role" in clean) and role not in CONTACT_ORDER:
        raise Invalid(f"Role must be one of: {', '.join(CONTACT_ORDER)}.")
    email = clean.get("email")
    if email is not None and not email.lower().endswith(".example"):
        raise Invalid("Demo contacts must use an email address ending in .example.")
    if require_role and not (clean.get("name") or clean.get("organisation")):
        raise Invalid("A contact needs a name or an organisation.")
    return clean
