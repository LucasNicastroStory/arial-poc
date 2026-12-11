"""Seed the ten portfolio loans through the real intake pipeline as actor `seed` (research R12)."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from arial.adapters.clock.settings import SettingsClock
from arial.adapters.db.models import Communication, Contact, DefaultCase, Loan
from arial.application.audit import SEED, AuditWriter
from arial.application.intake_service import Adapters, IntakeService
from arial.bootstrap import Container
from arial.domain.intake.flags import ACCEPTABLE, FlagCode


@dataclass(frozen=True)
class SeedResult:
    activated: list[str]
    skipped: list[str]
    failed: list[tuple[str, str]]
    cases: list[str] = field(default_factory=list)
    communications: int = 0
    alerts: int = 0


def seed_portfolio(engine: Engine, c: Container) -> SeedResult:
    adapters = Adapters(c.documents, c.pages, c.queue, c.ledger, c.llm)
    activated: list[str] = []
    skipped: list[str] = []
    failed: list[tuple[str, str]] = []
    seeded = [
        p
        for p in sorted(
            (c.queue.package(k) for k in _all_keys(c)), key=lambda p: p.key if p else ""
        )
        if p is not None and not p.in_queue
    ]
    for package in seeded:
        with Session(engine, expire_on_commit=False) as session:
            if session.scalar(select(Loan.id).where(Loan.loan_number == package.loan_number)):
                skipped.append(package.key)
                continue
            svc = IntakeService(session, adapters, AuditWriter(session))
            intake = svc.start_from_queue(package.key, SEED, allow_seeded=True)
            svc.submit(intake.id, SEED)
            session.commit()
            svc.process(intake.id, SEED)
            intake = svc.get(intake.id)
            if intake.status == "INCOMPLETE" and svc.late_files_available(intake):
                svc.add_late_files(intake.id, SEED)
                svc.submit(intake.id, SEED)
                session.commit()
                svc.process(intake.id, SEED)
                intake = svc.get(intake.id)
            if intake.status != "DATA_REVIEW":
                failed.append((package.key, f"intake stopped at {intake.status}"))
                session.rollback()
                continue
            for flag in svc.flags(intake.id):
                if flag.status != "OPEN":
                    continue
                if FlagCode(flag.code) not in ACCEPTABLE or flag.document_id is not None:
                    failed.append((package.key, f"cannot resolve {flag.code}"))
                    break
                svc.resolve_flag(intake.id, flag.id, "ACCEPT", SEED, reason="Seed data")
            else:
                svc.activate(intake.id, SEED)
                session.commit()
                activated.append(package.key)
    cases = seed_default_cases(engine, c)
    comms = seed_communications(engine, c)
    alerts = seed_alerts(engine, c, activated)
    return SeedResult(activated, skipped, failed, cases, comms, alerts)


def seed_default_cases(engine: Engine, c: Container) -> list[str]:
    """Seeded default cases (04 section 6.5: Loan H pending, Loan I approved). Safe to repeat."""
    path = c.seed_dir / "default_cases.json"
    if not path.is_file():
        return []
    raw: dict[str, dict[str, str]] = json.loads(path.read_text(encoding="utf-8"))
    seeded: list[str] = []
    with Session(engine) as session:
        audit = AuditWriter(session)
        for key, case in sorted(raw.items()):
            loan_file = json.loads((c.seed_dir / "loans" / f"{key}.json").read_text("utf-8"))
            loan = session.scalar(select(Loan).where(Loan.loan_number == loan_file["loanNumber"]))
            if loan is None:
                continue
            if session.scalar(select(DefaultCase.id).where(DefaultCase.loan_id == loan.id)):
                continue
            approved = case.get("approved")
            row = DefaultCase(
                loan_id=loan.id,
                status="APPROVED" if approved else "PENDING_APPROVAL",
                reason=case["reason"],
                initiated_by=case["by"],
                initiated_on=dt.date.fromisoformat(case["initiated"]),
                decided_by=case.get("approver"),
                decided_on=dt.date.fromisoformat(approved) if approved else None,
                decision_reason=case.get("approveReason"),
                notice_sent_on=(
                    dt.date.fromisoformat(case["noticeSent"]) if case.get("noticeSent") else None
                ),
                notice_method=case.get("method"),
            )
            session.add(row)
            session.flush()
            row.evidence = _evidence_at(session, c, loan, row.initiated_on)
            audit.record(
                SEED,
                "DEFAULT_CASE_SEEDED",
                entity="default_case",
                entity_id=row.id,
                loan_id=loan.id,
                after={
                    "status": row.status,
                    "initiated_by": row.initiated_by,
                    "initiated_on": case["initiated"],
                    "decided_by": row.decided_by,
                    "decided_on": approved,
                    "notice_sent_on": case.get("noticeSent"),
                },
            )
            seeded.append(key)
        session.commit()
    return seeded


def _all_keys(c: Container) -> list[str]:
    return sorted(p.name.removesuffix(".json") for p in (c.seed_dir / "loans").glob("*.json"))


CONTACT_ROLES = {
    "Borrower primary": "BORROWER_PRIMARY",
    "Borrower secondary": "BORROWER_SECONDARY",
}


def seed_communications(engine: Engine, c: Container) -> int:
    """Past emails and calls from seed/activity.json (04 section 6). Safe to repeat."""
    path = c.seed_dir / "activity.json"
    if not path.is_file():
        return 0
    raw: dict[str, list[dict[str, Any]]] = json.loads(path.read_text(encoding="utf-8"))
    added = 0
    with Session(engine) as session:
        audit = AuditWriter(session)
        for key, items in sorted(raw.items()):
            loan_file = json.loads((c.seed_dir / "loans" / f"{key}.json").read_text("utf-8"))
            loan = session.scalar(select(Loan).where(Loan.loan_number == loan_file["loanNumber"]))
            if loan is None:
                continue
            if session.scalar(select(Communication.id).where(Communication.loan_id == loan.id)):
                continue
            contacts = list(session.scalars(select(Contact).where(Contact.loan_id == loan.id)))
            for item in items:
                role = CONTACT_ROLES.get(item.get("contactRole", ""), "BORROWER_PRIMARY")
                contact = next((x for x in contacts if x.role == role), None)
                promise = item.get("promise") or {}
                comm = Communication(
                    loan_id=loan.id,
                    channel=item["channel"],
                    occurred_on=dt.date.fromisoformat(item["date"]),
                    by_user=item["by"],
                    contact_id=contact.id if contact else None,
                    to_address=contact.email if contact and item["channel"] == "EMAIL" else None,
                    cc=item.get("cc"),
                    subject=item.get("subject"),
                    body=item.get("body"),
                    outcome=item.get("outcome"),
                    notes=item.get("notes"),
                    promise_date=(
                        dt.date.fromisoformat(promise["date"]) if promise.get("date") else None
                    ),
                    promise_amount=Decimal(promise["amount"]) if promise.get("amount") else None,
                )
                session.add(comm)
                session.flush()
                audit.record(
                    SEED,
                    "COMMUNICATION_SEEDED",
                    entity="communication",
                    entity_id=comm.id,
                    loan_id=loan.id,
                    after={"channel": comm.channel, "date": item["date"], "by": item["by"]},
                )
                added += 1
        session.commit()
    return added


def seed_alerts(engine: Engine, c: Container, activated: list[str]) -> int:
    """Set the activation date of newly seeded loans and evaluate every loan's alerts (FR-303)."""
    from arial.application.alert_service import AlertService
    from arial.application.loan_service import LoanService
    from arial.config import get_settings

    clock = SettingsClock(engine, get_settings().arial_as_of_date)
    numbers = {
        json.loads((c.seed_dir / "loans" / f"{k}.json").read_text("utf-8"))["loanNumber"]
        for k in activated
    }
    with Session(engine) as session:
        for loan in session.scalars(select(Loan).where(Loan.loan_number.in_(numbers))):
            loan.activated_on = clock.today()
        session.flush()
        alerts = AlertService(session, LoanService(session, c.ledger, clock))
        count = alerts.evaluate_all(SEED)
        session.commit()
    return count


def _evidence_at(session: Session, c: Container, loan: Loan, day: dt.date) -> dict[str, Any]:
    """The evidence the seeded initiator would have seen on the initiation date (US-19)."""
    from arial.adapters.clock.fixed import FixedClock
    from arial.application.alert_service import AlertService
    from arial.application.default_service import DefaultService
    from arial.application.loan_service import LoanService

    loans = LoanService(session, c.ledger, FixedClock(day))
    svc = DefaultService(
        session, loans, AlertService(session, loans), c.documents, c.notices, "seed"
    )
    return svc.preview(loan.id).evidence.to_json()
