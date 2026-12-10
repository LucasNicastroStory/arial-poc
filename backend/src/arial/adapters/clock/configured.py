"""Clock adapter that returns the configured as-of date (FR-005)."""

from __future__ import annotations

import datetime as dt

from arial.config import Settings


class ConfiguredClock:
    def __init__(self, settings: Settings) -> None:
        self._as_of = settings.arial_as_of_date

    def today(self) -> dt.date:
        return self._as_of
