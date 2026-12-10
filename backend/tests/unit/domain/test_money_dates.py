"""Money, percent and date helpers (Constitution II, III)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from arial.domain.dates import add_months, parse_date
from arial.domain.money import money_display, money_str, parse_money, parse_pct, round_half_up


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1250000.00", "1250000.00"),
        ("1,250,000.00", "1250000.00"),
        ("$9,319.66", "9319.66"),
        ("465.98", "465.98"),
        ("0", "0.00"),
    ],
)
def test_parse_money(raw: str, expected: str) -> None:
    assert parse_money(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", ["", "abc", "1.2.3", "12,34x"])
def test_parse_money_rejects(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_money(raw)


def test_parse_pct() -> None:
    assert parse_pct("6.50") == Decimal("6.50")
    assert parse_pct("5.00%") == Decimal("5.00")
    with pytest.raises(ValueError):
        parse_pct("five")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2.345", "2.35"),
        ("2.344", "2.34"),
        ("-2.345", "-2.35"),
        ("6770.8333", "6770.83"),
        ("0.005", "0.01"),
    ],
)
def test_round_half_up(value: str, expected: str) -> None:
    assert round_half_up(Decimal(value)) == Decimal(expected)


def test_money_strings() -> None:
    assert money_str(Decimal("1250000")) == "1250000.00"
    assert money_display(Decimal("1250000")) == "1,250,000.00"


@pytest.mark.parametrize(
    ("start", "months", "expected"),
    [
        (dt.date(2022, 4, 1), 59, dt.date(2027, 3, 1)),
        (dt.date(2026, 1, 31), 1, dt.date(2026, 2, 28)),
        (dt.date(2024, 1, 31), 1, dt.date(2024, 2, 29)),
        (dt.date(2026, 12, 20), 1, dt.date(2027, 1, 20)),
    ],
)
def test_add_months(start: dt.date, months: int, expected: dt.date) -> None:
    assert add_months(start, months) == expected


def test_parse_date() -> None:
    assert parse_date("2027-03-01") == dt.date(2027, 3, 1)
    with pytest.raises(ValueError):
        parse_date("March 1, 2027")
