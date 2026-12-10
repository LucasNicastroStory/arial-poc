"""SettingsClock: the shared demo as-of date, else ARIAL_AS_OF_DATE (FR-904, research R11)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import SystemSettings


class SettingsClock:
    def __init__(self, engine: Engine, default: dt.date) -> None:
        self._engine = engine
        self._default = default

    def today(self) -> dt.date:
        with Session(self._engine) as session:
            stored = session.scalar(select(SystemSettings.as_of_date).where(SystemSettings.id == 1))
        return stored or self._default
