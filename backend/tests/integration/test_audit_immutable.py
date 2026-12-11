"""The audit log is append-only (FR-901, Constitution IV), and migrations round-trip."""

from __future__ import annotations

import pytest
from alembic import command
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from arial.application.audit import Actor, AuditWriter
from tests.conftest import alembic_config

pytestmark = pytest.mark.integration


def test_update_and_delete_are_rejected(db_engine: Engine) -> None:
    with Session(db_engine) as session:
        event = AuditWriter(session).record(
            Actor.user("u-ops-01"), "TEST_EVENT", entity="test", entity_id="1"
        )
        session.commit()
        event_id = event.id
    for statement in (
        "UPDATE audit_events SET action = 'CHANGED' WHERE id = :id",
        "DELETE FROM audit_events WHERE id = :id",
    ):
        with pytest.raises(DBAPIError, match="append-only"), db_engine.begin() as conn:
            conn.execute(text(statement), {"id": event_id})
    with db_engine.connect() as conn:
        assert (
            conn.scalar(text("SELECT action FROM audit_events WHERE id = :id"), {"id": event_id})
            == "TEST_EVENT"
        )


def test_migrations_downgrade_and_upgrade(db_url: str, db_engine: Engine) -> None:
    cfg = alembic_config(db_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    with db_engine.connect() as conn:
        tables = set(
            conn.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))
        )
    assert {
        "intakes",
        "documents",
        "extracted_fields",
        "flags",
        "loans",
        "contacts",
        "audit_events",
        "idempotency_keys",
        "system_settings",
        "users",
    } <= tables
