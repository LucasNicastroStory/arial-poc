"""Builds application services per request, and runs intake processing in the background."""

from __future__ import annotations

import logging
import uuid

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from arial.application.alert_service import AlertService, open_counts
from arial.application.audit import Actor, AuditWriter
from arial.application.default_service import DefaultService
from arial.application.intake_service import Adapters, IntakeService
from arial.application.loan_service import LoanService
from arial.application.outreach_service import OutreachService
from arial.application.ports import Clock
from arial.bootstrap import Container
from arial.config import Settings

log = logging.getLogger("arial.intake")


def adapters(c: Container) -> Adapters:
    return Adapters(documents=c.documents, pages=c.pages, queue=c.queue, ledger=c.ledger, llm=c.llm)


def intake_service(session: Session, c: Container, request_id: str | None = None) -> IntakeService:
    return IntakeService(session, adapters(c), AuditWriter(session, request_id))


def loan_service(session: Session, c: Container, clock: Clock) -> LoanService:
    return LoanService(session, c.ledger, clock, open_alerts=lambda ids: open_counts(session, ids))


def alert_service(session: Session, c: Container, clock: Clock) -> AlertService:
    return AlertService(session, loan_service(session, c, clock))


def outreach_service(
    session: Session, c: Container, clock: Clock, settings: Settings
) -> OutreachService:
    loans = loan_service(session, c, clock)
    return OutreachService(
        session,
        loans,
        AlertService(session, loans),
        c.writer,
        c.mailer,
        settings.arial_lender_name,
    )


def default_service(
    session: Session, c: Container, clock: Clock, settings: Settings
) -> DefaultService:
    loans = loan_service(session, c, clock)
    return DefaultService(
        session,
        loans,
        AlertService(session, loans),
        c.documents,
        c.notices,
        settings.arial_lender_name,
    )


def run_processing(engine: Engine, c: Container, intake_id: uuid.UUID, actor_id: str) -> None:
    """Background task: classify, extract and check. Leaves a Retry path on any failure."""
    with Session(engine, expire_on_commit=False) as session:
        try:
            intake_service(session, c).process(intake_id, Actor.user(actor_id))
        except Exception:  # keep the API alive; the intake shows Retry
            session.rollback()
            log.exception("intake processing failed", extra={"intake_id": str(intake_id)})
