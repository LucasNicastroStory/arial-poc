"""Default cases (US-19, US-20, FR-401 to FR-408, BR-401 to BR-405).

Maker-checker: collections initiates, a different person with the credit officer role decides.
Every transition is audited and idempotent: repeating the state a case is already in returns it
unchanged; a conflicting transition is refused (BR-403).
"""

from __future__ import annotations

import datetime as dt
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from arial.adapters.db.models import Contact, DefaultCase, Document, Loan, User
from arial.application.alert_service import AlertService
from arial.application.audit import Actor, AuditWriter
from arial.application.errors import Conflict, Forbidden, Invalid, NotFound
from arial.application.loan_service import LoanContext, LoanService
from arial.application.ports import DocumentStore, NoticeRenderer
from arial.domain.alerts import SUPERSEDED_ON_DEFAULT
from arial.domain.default import Evidence, Notice, Party, eligibility, evidence, notice
from arial.domain.terms import parse_int

LIVE = ("PENDING_APPROVAL", "APPROVED")
NOTICE_METHODS = ("Certified mail", "Courier", "Hand delivery", "Email and certified mail")


@dataclass(frozen=True)
class Preview:
    ctx: LoanContext
    eligible: bool
    why: str
    evidence: Evidence
    notice: Notice


@dataclass(frozen=True)
class CaseView:
    case: DefaultCase
    loan: Loan
    current: Evidence
    notice: Notice
    stage: str


class DefaultService:
    def __init__(
        self,
        session: Session,
        loans: LoanService,
        alerts: AlertService,
        documents: DocumentStore,
        renderer: NoticeRenderer,
        lender_name: str,
    ) -> None:
        self.s = session
        self.loans = loans
        self.alerts = alerts
        self.documents = documents
        self.renderer = renderer
        self.lender_name = lender_name

    # ---------------------------------------------------------------- evidence and notice
    def _parties(self, loan: Loan) -> tuple[Party | None, tuple[Party, ...], str]:
        contacts = list(self.s.scalars(select(Contact).where(Contact.loan_id == loan.id)))

        def party(c: Contact) -> Party:
            return Party(c.name or c.organisation or "", c.organisation, c.address, c.email)

        borrower = next((party(c) for c in contacts if c.role == "NOTICE_BORROWER"), None)
        guarantors = tuple(party(c) for c in contacts if c.role == "GUARANTOR")
        lender = next((c for c in contacts if c.role == "NOTICE_LENDER"), None)
        lender_address = (
            lender.address if lender and lender.address else None
        ) or "Address on file"
        return borrower, guarantors, lender_address

    def _evidence(self, ctx: LoanContext) -> Evidence:
        borrower, guarantors, _ = self._parties(ctx.loan)
        cure_raw = (ctx.loan.agreement or {}).get("cure_days")
        cure = parse_int(cure_raw) if cure_raw else None
        return evidence(ctx.snap, ctx.stage, cure, borrower, guarantors)

    def _notice(self, ctx: LoanContext, ev: Evidence, *, draft: bool, signer: str) -> Notice:
        _, _, lender_address = self._parties(ctx.loan)
        return notice(
            ev,
            draft=draft,
            borrower_name=ctx.loan.borrower_legal_name,
            lender_name=self.lender_name,
            lender_address=lender_address,
            loan_number=ctx.loan.loan_number,
            note_date=ctx.note.note_date,
            original_principal=ctx.servicing.principal,
            signer_name=signer,
        )

    def _live_case(self, loan_id: uuid.UUID) -> DefaultCase | None:
        return self.s.scalar(
            select(DefaultCase).where(DefaultCase.loan_id == loan_id, DefaultCase.status.in_(LIVE))
        )

    def preview(self, loan_id: uuid.UUID) -> Preview:
        ctx = self.loans.load(loan_id)
        ok, why = eligibility(ctx.stage, self._live_case(ctx.loan.id) is not None)
        ev = self._evidence(ctx)
        return Preview(
            ctx,
            ok,
            why,
            ev,
            self._notice(ctx, ev, draft=True, signer="Credit officer, on approval"),
        )

    # ---------------------------------------------------------------- reads
    def get(self, case_id: uuid.UUID) -> DefaultCase:
        case = self.s.get(DefaultCase, case_id, with_for_update=True)
        if case is None:
            raise NotFound("No such default case.")
        return case

    def view(self, case_id: uuid.UUID) -> CaseView:
        case = self.get(case_id)
        ctx = self.loans.load(case.loan_id)
        ev = self._evidence(ctx)
        names = self.loans.user_names()
        signer = names.get(case.decided_by or "", "Credit officer, on approval")
        final = case.status == "APPROVED"
        if final and case.decided_on is not None:
            ctx = self.loans.context(ctx.loan, case.decided_on)
            ev = self._evidence(ctx)
        return CaseView(
            case, ctx.loan, ev, self._notice(ctx, ev, draft=not final, signer=signer), ctx.stage
        )

    def list_cases(self, statuses: tuple[str, ...] = ()) -> list[tuple[DefaultCase, Loan]]:
        q = select(DefaultCase, Loan).join(Loan, Loan.id == DefaultCase.loan_id)
        if statuses:
            q = q.where(DefaultCase.status.in_(statuses))
        rows = self.s.execute(q.order_by(DefaultCase.initiated_on, DefaultCase.created_at)).all()
        return [(c, loan) for c, loan in rows]

    def for_loan(self, loan_id: uuid.UUID) -> list[DefaultCase]:
        return list(
            self.s.scalars(
                select(DefaultCase)
                .where(DefaultCase.loan_id == loan_id)
                .order_by(DefaultCase.created_at.desc())
            )
        )

    # ---------------------------------------------------------------- transitions
    def _audit(self, actor: Actor, action: str, case: DefaultCase, **after: object) -> None:
        AuditWriter(self.s).record(
            actor,
            action,
            entity="default_case",
            entity_id=case.id,
            loan_id=case.loan_id,
            after={"status": case.status, **after},
        )

    def initiate(self, loan_id: uuid.UUID, reason: str, user: User) -> DefaultCase:
        if len(reason.strip()) < 3:
            raise Invalid("Give an internal reason for the default.")
        p = self.preview(loan_id)
        if not p.eligible:
            raise Conflict(p.why + " (BR-401)")
        today = self.loans.clock.today()
        case = DefaultCase(
            id=uuid.uuid4(),
            loan_id=p.ctx.loan.id,
            status="PENDING_APPROVAL",
            reason=reason.strip(),
            initiated_by=user.id,
            initiated_on=today,
            evidence=p.evidence.to_json(),
        )
        self.s.add(case)
        self.s.flush()
        self._audit(
            Actor.user(user.id), "DEFAULT_INITIATED", case, reason=case.reason, dpd=p.evidence.dpd
        )
        self.alerts.evaluate_loan(p.ctx.loan)
        return case

    def withdraw(self, case_id: uuid.UUID, reason: str, user: User) -> DefaultCase:
        case = self.get(case_id)
        if case.status == "WITHDRAWN":
            return case
        if case.initiated_by != user.id:
            raise Forbidden("Only the person who initiated the case can withdraw it.")
        if case.status != "PENDING_APPROVAL":
            raise Conflict(f"Only a pending case can be withdrawn; this one is {case.status}.")
        if len(reason.strip()) < 3:
            raise Invalid("Give a reason for withdrawing.")
        case.status, case.decided_by = "WITHDRAWN", user.id
        case.decided_on, case.decision_reason = self.loans.clock.today(), reason.strip()
        self.s.flush()
        self._audit(Actor.user(user.id), "DEFAULT_WITHDRAWN", case, reason=case.decision_reason)
        self.alerts.evaluate_loan(self.loans.get(case.loan_id))
        return case

    def decide(self, case_id: uuid.UUID, decision: str, reason: str, user: User) -> DefaultCase:
        if decision not in ("APPROVE", "REJECT"):
            raise Invalid("Decision must be APPROVE or REJECT.")
        case = self.get(case_id)
        target = "APPROVED" if decision == "APPROVE" else "REJECTED"
        if case.status == target:
            return case  # repeating a transition changes nothing (FR-408)
        if user.role != "credit_officer":
            raise Forbidden("Only a credit officer can decide a default (BR-402).")
        if case.initiated_by == user.id:
            raise Forbidden("The person who initiated a default cannot decide it (BR-402).")
        if case.status != "PENDING_APPROVAL":
            raise Conflict(f"Only a pending case can change; this one is {case.status} (BR-403).")
        if len(reason.strip()) < 3 and decision == "REJECT":
            raise Invalid("Give a reason for rejecting.")
        actor = Actor.user(user.id)
        today = self.loans.clock.today()
        case.status, case.decided_by, case.decided_on = target, user.id, today
        case.decision_reason = reason.strip() or None
        self.s.flush()
        loan = self.loans.get(case.loan_id)
        if decision == "APPROVE":
            doc = self._store_notice(case, loan, user)
            self._audit(
                actor,
                "DEFAULT_APPROVED",
                case,
                reason=case.decision_reason,
                notice_document_id=str(doc.id),
            )
            # BR-405: delinquency and broken-promise alerts are superseded; AL-10 opens.
            self.alerts.evaluate_loan(loan, actor, supersede=SUPERSEDED_ON_DEFAULT)
        else:
            self._audit(actor, "DEFAULT_REJECTED", case, reason=case.decision_reason)
            self.alerts.evaluate_loan(loan, actor)
        return case

    def _store_notice(self, case: DefaultCase, loan: Loan, user: User) -> Document:
        ctx = self.loans.context(loan, case.decided_on)
        ev = self._evidence(ctx)
        pdf = self.renderer.pdf(self._notice(ctx, ev, draft=False, signer=user.name))
        stored = self.documents.put(pdf)
        date = (case.decided_on or ctx.as_of).isoformat()
        doc = Document(
            id=uuid.uuid4(),
            intake_id=None,
            loan_id=loan.id,
            filename=f"Notice_of_Default_{loan.loan_number}_{date}.pdf",
            size_bytes=stored.size,
            sha256=stored.sha256,
            storage_key=stored.key,
            page_count=_page_count(pdf),
            doc_type="NOTICE_OF_DEFAULT",
            state="SKIPPED",
            added_by=user.id,
        )
        self.s.add(doc)
        self.s.flush()
        case.notice_document_id = doc.id
        return doc

    def mark_sent(
        self, case_id: uuid.UUID, method: str, sent_on: dt.date, user: User
    ) -> DefaultCase:
        case = self.get(case_id)
        if case.status != "APPROVED":
            raise Conflict("The notice can be marked as sent only after the default is approved.")
        if case.notice_sent_on is not None:
            if (case.notice_sent_on, case.notice_method) == (sent_on, method):
                return case
            raise Conflict("The notice is already marked as sent.")
        if method not in NOTICE_METHODS:
            raise Invalid(f"Method must be one of: {', '.join(NOTICE_METHODS)}.")
        today = self.loans.clock.today()
        if case.decided_on and sent_on < case.decided_on:
            raise Invalid("The notice cannot be sent before the default was approved.")
        if sent_on > today:
            raise Invalid("The sent date cannot be after the as-of date.")
        case.notice_sent_on, case.notice_method = sent_on, method
        self.s.flush()
        actor = Actor.user(user.id)
        self._audit(actor, "NOTICE_MARKED_SENT", case, method=method, sent_on=sent_on.isoformat())
        al10 = next(
            (
                a
                for a in self.alerts.for_loan(case.loan_id)
                if a.rule == "AL-10" and a.anchor == str(case.id)
            ),
            None,
        )
        if al10 is not None:
            self.alerts.action(al10, actor)
        self.alerts.evaluate_loan(self.loans.get(case.loan_id), actor)
        return case


def _page_count(pdf: bytes) -> int:
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(pdf)
    try:
        return len(doc)
    finally:
        doc.close()
