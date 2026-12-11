"""Outreach (US-16, US-17): AG-04 drafts from facts, BR-305 check, send, calls and promises.

Email leaves only through the Mailer port, to a `.example` contact on the loan (FR-307, FR-311,
BR-306). Every send, confirmation and call is audited and logged as a communication (FR-308).
"""

from __future__ import annotations

import datetime as dt
import uuid
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import Alert, Communication, Contact, Outreach, User
from arial.application.alert_service import LIVE, AlertService
from arial.application.audit import Actor, AgentRun, AuditWriter
from arial.application.brief_service import build_facts
from arial.application.errors import Conflict, Invalid, NotFound
from arial.application.loan_service import LoanContext, LoanService
from arial.application.ports import Mailer, OutboundEmail, Writer
from arial.domain.brief import Fact, Facts, SourceRef
from arial.domain.factcheck import Found, display_date, unmatched
from arial.domain.money import money_display

CALL_OUTCOMES = ("REACHED", "LEFT_VOICEMAIL", "NO_ANSWER", "PROMISE_TO_PAY", "DISPUTE")
ACTIONING_OUTCOMES = ("REACHED", "PROMISE_TO_PAY", "DISPUTE")


@dataclass(frozen=True)
class CheckedDraft:
    outreach: Outreach
    unmatched: list[Found]
    alert: Alert | None
    contact: Contact


def _fig(key: str, label: str, value: str) -> Fact:
    return Fact(key, label, value, SourceRef("figure", key, label))


def first_name(contact: Contact) -> str:
    if contact.name:
        return contact.name.split()[0]
    return f"{contact.organisation or 'team'} team" if contact.organisation else "team"


def outreach_facts(
    ctx: LoanContext,
    loans: LoanService,
    contact: Contact,
    sender: User,
    lender: str,
    alert: Alert | None,
) -> Facts:
    """The brief's facts plus what an email needs: recipient, sender, installments, alert."""
    rm = loans.user_names().get(ctx.loan.rm_user_id or "")
    base = build_facts(ctx, loans.sourced_fields(ctx.loan), rm)
    items = list(base.items)
    items += [
        _fig("recipient_name", "Recipient", contact.name or contact.organisation or ""),
        _fig("recipient_first_name", "Recipient first name", first_name(contact)),
        _fig("sender_name", "Sender", sender.name),
        _fig("lender_name", "Lender", lender),
        _fig("as_of", "As-of date", display_date(ctx.as_of)),
    ]
    for r in ctx.snap.past_due:
        items += [
            _fig(
                f"pd_{r.number}_amount", f"Installment {r.number} unpaid", money_display(r.unpaid)
            ),
            _fig(f"pd_{r.number}_due", f"Installment {r.number} due", display_date(r.due_date)),
        ]
        if r.late_charge_unpaid > 0:
            items.append(
                _fig(
                    f"pd_{r.number}_late",
                    f"Installment {r.number} late charge",
                    money_display(r.late_charge_unpaid),
                )
            )
    first = ctx.snap.installments[0]
    items += [
        _fig("first_amount", "First installment", money_display(first.payment)),
        _fig("first_due", "First installment due", display_date(first.due_date)),
    ]
    if alert is not None:
        items.append(_fig("alert_rule", "Alert", alert.rule))
        for key, value in (alert.figures or {}).items():
            shown = display_date(dt.date.fromisoformat(value)) if _is_iso(value) else value
            items.append(_fig(f"alert_{key}", key.replace("_", " "), shown))
    return Facts(base.loan_number, base.as_of, tuple(items))


def _is_iso(value: str) -> bool:
    try:
        dt.date.fromisoformat(value)
        return len(value) == 10
    except ValueError:
        return False


def facts_to_json(facts: Facts) -> dict[str, Any]:
    return {
        "loan_number": facts.loan_number,
        "as_of": facts.as_of,
        "items": [{"key": f.key, "label": f.label, "value": f.value} for f in facts.items],
    }


def facts_from_json(data: dict[str, Any]) -> Facts:
    return Facts(
        data["loan_number"],
        data["as_of"],
        tuple(_fig(i["key"], i["label"], i["value"]) for i in data["items"]),
    )


class OutreachService:
    def __init__(
        self,
        session: Session,
        loans: LoanService,
        alerts: AlertService,
        writer: Writer,
        mailer: Mailer | None,
        lender: str,
    ) -> None:
        self.s = session
        self.loans = loans
        self.alerts = alerts
        self.writer = writer
        self.mailer = mailer
        self.lender = lender

    def _contact(self, loan_id: uuid.UUID, contact_id: uuid.UUID, *, email: bool) -> Contact:
        contact = self.s.get(Contact, contact_id)
        if contact is None or contact.loan_id != loan_id:
            raise Invalid("The recipient must be a contact on this loan (FR-311).")
        if email:
            if not contact.email:
                raise Invalid("This contact has no email address.")
            if not contact.email.lower().endswith(".example"):
                raise Invalid("Demo email goes only to .example addresses (BR-306).")
        return contact

    def _alert(self, loan_id: uuid.UUID, alert_id: uuid.UUID | None) -> Alert | None:
        if alert_id is None:
            return None
        alert = self.alerts.get(alert_id)
        if alert.loan_id != loan_id:
            raise Invalid("That alert belongs to another loan.")
        return alert

    def draft(
        self,
        loan_id: uuid.UUID,
        contact_id: uuid.UUID,
        alert_id: uuid.UUID | None,
        user: User,
    ) -> CheckedDraft:
        ctx = self.loans.load(loan_id)
        contact = self._contact(ctx.loan.id, contact_id, email=True)
        alert = self._alert(ctx.loan.id, alert_id)
        if alert is not None and alert.status not in LIVE:
            raise Conflict(f"The alert is {alert.status.lower()}; reach out from an open alert.")
        facts = outreach_facts(ctx, self.loans, contact, user, self.lender, alert)
        written = self.writer.outreach(facts, alert.rule if alert else None)
        row = Outreach(
            id=uuid.uuid4(),
            loan_id=ctx.loan.id,
            alert_id=alert.id if alert else None,
            contact_id=contact.id,
            subject=written.subject,
            body=written.body,
            facts=facts_to_json(facts),
            confirmed=[],
            model_id=written.model_id,
            model_version=written.model_version,
            prompt_version=written.prompt_version,
            created_by=user.id,
        )
        self.s.add(row)
        self.s.flush()
        bad = self._unmatched(row)
        AuditWriter(self.s).record(
            Actor.user(user.id),
            "OUTREACH_DRAFTED",
            entity="outreach",
            entity_id=row.id,
            loan_id=ctx.loan.id,
            after={
                "alert": alert.rule if alert else None,
                "to": contact.email,
                "unmatched": [b.raw for b in bad],
            },
            agent=AgentRun(
                "AG-04", written.model_id, written.model_version, written.prompt_version
            ),
        )
        return CheckedDraft(row, bad, alert, contact)

    def _unmatched(self, row: Outreach) -> list[Found]:
        facts = facts_from_json(row.facts)
        found = unmatched(f"{row.subject}\n{row.body}", facts.allowed())
        return [f for f in found if f.raw not in row.confirmed]

    def get(self, outreach_id: uuid.UUID) -> CheckedDraft:
        row = self.s.get(Outreach, outreach_id)
        if row is None:
            raise NotFound("No such outreach draft.")
        contact = self.s.get(Contact, row.contact_id)
        assert contact is not None
        alert = self.s.get(Alert, row.alert_id) if row.alert_id else None
        return CheckedDraft(row, self._unmatched(row), alert, contact)

    def update(
        self,
        outreach_id: uuid.UUID,
        actor: Actor,
        *,
        subject: str | None = None,
        body: str | None = None,
        confirm: list[str] | None = None,
    ) -> CheckedDraft:
        draft = self.get(outreach_id)
        row = draft.outreach
        if row.status != "DRAFT":
            raise Conflict("This email has already been sent.")
        if subject is not None:
            if not subject.strip():
                raise Invalid("The subject cannot be empty.")
            row.subject = subject
        if body is not None:
            if not body.strip():
                raise Invalid("The body cannot be empty.")
            row.body = body
        current = {
            f.raw
            for f in unmatched(f"{row.subject}\n{row.body}", facts_from_json(row.facts).allowed())
        }
        audit = AuditWriter(self.s)
        for raw in confirm or []:
            if raw not in current:
                raise Invalid(f"{raw!r} is not an unmatched value in this draft.")
            if raw in row.confirmed:
                continue
            row.confirmed = [*row.confirmed, raw]
            audit.record(
                actor,
                "OUTREACH_VALUE_CONFIRMED",
                entity="outreach",
                entity_id=row.id,
                loan_id=row.loan_id,
                after={"value": raw, "reason": "Confirmed by the sender (BR-305)"},
            )
        # confirmations only count for values still in the text
        row.confirmed = [c for c in row.confirmed if c in current]
        self.s.flush()
        return self.get(row.id)

    def send(self, outreach_id: uuid.UUID, user: User) -> CheckedDraft:
        draft = self.get(outreach_id)
        row = draft.outreach
        if row.status == "SENT":
            return draft  # sending twice sends once
        if draft.unmatched:
            values = ", ".join(f.raw for f in draft.unmatched)
            raise Conflict(
                f"Fix or confirm these values first; they are not in the loan's facts: {values} "
                "(BR-305)."
            )
        if self.mailer is None:
            raise Conflict("Email is not configured.")
        contact = self._contact(row.loan_id, row.contact_id, email=True)
        if draft.alert is not None and draft.alert.status not in LIVE:
            raise Conflict(f"The alert is {draft.alert.status.lower()}.")
        receipt = self.mailer.send(
            OutboundEmail(
                to_name=contact.name or contact.organisation or "",
                to_address=contact.email or "",
                from_name=user.name,
                from_address=user.email,
                subject=row.subject,
                body=row.body,
            ),
            idempotency_key=str(row.id),
        )
        comm = Communication(
            id=uuid.uuid4(),
            loan_id=row.loan_id,
            channel="EMAIL",
            occurred_on=self.loans.clock.today(),
            by_user=user.id,
            contact_id=contact.id,
            to_address=contact.email,
            subject=row.subject,
            body=row.body,
            alert_id=row.alert_id,
            message_id=receipt.message_id,
        )
        self.s.add(comm)
        row.status, row.sent_at, row.communication_id = "SENT", func.now(), comm.id
        self.s.flush()
        actor = Actor.user(user.id)
        AuditWriter(self.s).record(
            actor,
            "OUTREACH_SENT",
            entity="outreach",
            entity_id=row.id,
            loan_id=row.loan_id,
            after={
                "to": contact.email,
                "subject": row.subject,
                "message_id": receipt.message_id,
                "confirmed": row.confirmed,
            },
        )
        if draft.alert is not None:
            self.alerts.action(draft.alert, actor, outreach_id=row.id, communication_id=comm.id)
        self.s.flush()
        return self.get(row.id)

    def log_call(
        self,
        loan_id: uuid.UUID,
        user: User,
        *,
        outcome: str,
        notes: str,
        contact_id: uuid.UUID | None = None,
        alert_id: uuid.UUID | None = None,
        promise_date: dt.date | None = None,
        promise_amount: str | None = None,
    ) -> Communication:
        loan = self.loans.get(loan_id)
        today = self.loans.clock.today()
        if outcome not in CALL_OUTCOMES:
            raise Invalid(f"Outcome must be one of: {', '.join(CALL_OUTCOMES)}.")
        if contact_id is not None:
            self._contact(loan.id, contact_id, email=False)
        alert = self._alert(loan.id, alert_id)
        amount: Decimal | None = None
        if outcome == "PROMISE_TO_PAY":
            if promise_date is None or not promise_amount:
                raise Invalid("A promise to pay needs a promised date and amount (US-17).")
            try:
                amount = Decimal(promise_amount.replace(",", "")).quantize(Decimal("0.01"))
            except InvalidOperation as exc:
                raise Invalid("The promised amount is not a number.") from exc
            if amount <= 0:
                raise Invalid("The promised amount must be more than zero.")
            if promise_date <= today:
                raise Invalid("The promised date must be after the as-of date.")
        comm = Communication(
            id=uuid.uuid4(),
            loan_id=loan.id,
            channel="CALL",
            occurred_on=today,
            by_user=user.id,
            contact_id=contact_id,
            outcome=outcome,
            notes=notes.strip() or None,
            promise_date=promise_date if outcome == "PROMISE_TO_PAY" else None,
            promise_amount=amount,
            alert_id=alert.id if alert else None,
        )
        self.s.add(comm)
        self.s.flush()
        actor = Actor.user(user.id)
        AuditWriter(self.s).record(
            actor,
            "CALL_LOGGED",
            entity="communication",
            entity_id=comm.id,
            loan_id=loan.id,
            after={
                "outcome": outcome,
                "notes": comm.notes,
                "alert": alert.rule if alert else None,
                "promise_date": comm.promise_date.isoformat() if comm.promise_date else None,
                "promise_amount": str(amount) if amount is not None else None,
            },
        )
        if alert is not None and outcome in ACTIONING_OUTCOMES:
            self.alerts.action(alert, actor, communication_id=comm.id)
        self.alerts.evaluate_loan(loan)
        return comm

    def communications(self, loan_id: uuid.UUID) -> list[Communication]:
        return list(
            self.s.scalars(
                select(Communication)
                .where(Communication.loan_id == loan_id)
                .order_by(Communication.occurred_on.desc(), Communication.created_at.desc())
            )
        )
