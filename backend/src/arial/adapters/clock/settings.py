"""SettingsClock: the shared demo as-of date, else ARIAL_AS_OF_DATE (FR-904, research R11)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from arial.adapters.db.models import SystemSettings


class SettingsClock:
    def __init__(self, engine: Engine, default: dt.date) -> None:
        self._engine = engine
        self._default = default

    def today(self) -> dt.date:
        try:
            with Session(self._engine) as session:
                stored = session.scalar(
                    select(SystemSettings.as_of_date).where(SystemSettings.id == 1)
                )
        except SQLAlchemyError:
            return self._default  # database down: the health page still shows the date
        return stored or self._default
