"""The shared demo as-of date (FR-904, research R11)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from arial.adapters.db.models import SystemSettings
from arial.application.audit import Actor, AuditWriter


def set_as_of(
    session: Session, audit: AuditWriter, actor: Actor, new: dt.date, old: dt.date
) -> None:
    row = session.get(SystemSettings, 1) or SystemSettings(id=1)
    row.as_of_date, row.updated_by, row.updated_at = new, actor.id, dt.datetime.now(dt.UTC)
    session.add(row)
    audit.record(
        actor,
        "AS_OF_CHANGED",
        entity="system",
        entity_id="as_of_date",
        before={"as_of": old.isoformat()},
        after={"as_of": new.isoformat()},
    )
