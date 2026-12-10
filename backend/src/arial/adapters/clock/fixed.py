"""A clock fixed to one date: used to compute figures as of a past business date."""

from __future__ import annotations

import datetime as dt


class FixedClock:
    def __init__(self, day: dt.date) -> None:
        self._day = day

    def today(self) -> dt.date:
        return self._day
