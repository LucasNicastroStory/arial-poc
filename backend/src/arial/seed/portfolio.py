"""Seed the ten portfolio loans through the real intake pipeline as actor `seed` (research R12)."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import Loan
from arial.application.audit import SEED, AuditWriter
from arial.application.intake_service import Adapters, IntakeService
from arial.bootstrap import Container
from arial.domain.intake.flags import ACCEPTABLE, FlagCode


@dataclass(frozen=True)
class SeedResult:
    activated: list[str]
    skipped: list[str]
    failed: list[tuple[str, str]]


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
    return SeedResult(activated, skipped, failed)


def _all_keys(c: Container) -> list[str]:
    return sorted(p.name.removesuffix(".json") for p in (c.seed_dir / "loans").glob("*.json"))
