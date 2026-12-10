"""Seed the ten portfolio loans through the real intake pipeline as actor `seed` (research R12)."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import DefaultCase, Loan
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
    return SeedResult(activated, skipped, failed, seed_default_cases(engine, c))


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
