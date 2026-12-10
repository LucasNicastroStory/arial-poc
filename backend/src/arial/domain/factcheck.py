"""Find currency amounts and dates in generated text and check them against facts.

Used by the loan brief (03 section 6, rule 2) and outreach drafts (BR-305). Pure.
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

# 1,234.56 / 1,234 / $1,234.56 / 1234.56 - but not percentages, and not part of a longer number.
_AMOUNT = re.compile(r"(?<![\d.,])\$?\s?(\d{1,3}(?:,\d{3})+(?:\.\d{2})?|\d+\.\d{2})(?![\d%]|\s?%)")
_MONTHS = {
    m: i
    for i, names in enumerate(
        (
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ),
        start=1,
    )
    for m in names
}
_MONTH = (
    r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?"
    r"|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_DMY = re.compile(rf"\b(\d{{1,2}}) {_MONTH}\.? (\d{{4}})\b", re.IGNORECASE)
_MDY = re.compile(rf"\b{_MONTH}\.? (\d{{1,2}}),? (\d{{4}})\b", re.IGNORECASE)


@dataclass(frozen=True)
class Found:
    raw: str
    start: int
    end: int


@dataclass(frozen=True)
class FoundAmount(Found):
    value: Decimal


@dataclass(frozen=True)
class FoundDate(Found):
    value: dt.date


def amounts_in(text: str) -> list[FoundAmount]:
    out = []
    for m in _AMOUNT.finditer(text):
        raw = m.group(0).strip()
        start = m.start() + m.group(0).index(raw)
        out.append(FoundAmount(raw, start, start + len(raw), Decimal(m.group(1).replace(",", ""))))
    return out


def _date(y: str, mo: int, d: str) -> dt.date | None:
    try:
        return dt.date(int(y), mo, int(d))
    except ValueError:
        return None


def dates_in(text: str) -> list[FoundDate]:
    found: list[FoundDate] = []
    for m in _ISO.finditer(text):
        if (d := _date(m.group(1), int(m.group(2)), m.group(3))) is not None:
            found.append(FoundDate(m.group(0), m.start(), m.end(), d))
    for m in _DMY.finditer(text):
        mo = _MONTHS[m.group(2).lower()]
        if (d := _date(m.group(3), mo, m.group(1))) is not None:
            found.append(FoundDate(m.group(0), m.start(), m.end(), d))
    for m in _MDY.finditer(text):
        mo = _MONTHS[m.group(1).lower()]
        if (d := _date(m.group(3), mo, m.group(2))) is not None:
            found.append(FoundDate(m.group(0), m.start(), m.end(), d))
    return sorted(found, key=lambda f: f.start)


@dataclass(frozen=True)
class Allowed:
    amounts: frozenset[Decimal]
    dates: frozenset[dt.date]

    @staticmethod
    def from_texts(texts: Iterable[str]) -> Allowed:
        amounts: set[Decimal] = set()
        dates: set[dt.date] = set()
        for t in texts:
            amounts.update(a.value for a in amounts_in(t))
            dates.update(d.value for d in dates_in(t))
        return Allowed(frozenset(amounts), frozenset(dates))


def unmatched(text: str, allowed: Allowed) -> list[Found]:
    """Every amount and date in `text` that is not one of the allowed values, in order."""
    out: list[Found] = [a for a in amounts_in(text) if a.value not in allowed.amounts]
    out += [d for d in dates_in(text) if d.value not in allowed.dates]
    return sorted(out, key=lambda f: f.start)


_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def display_date(d: dt.date) -> str:
    """'1 Dec 2026', the format used across the app and in generated text."""
    return f"{d.day} {_ABBR[d.month - 1]} {d.year}"
