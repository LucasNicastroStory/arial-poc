"""Money, percent and date helpers (Constitution II, III)."""

from __future__ import annotations

import datetime as dt
import time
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
        ("  $ 1,150,000.00  ", "1150000.00"),
        ("-12.50", "-12.50"),
    ],
)
def test_parse_money(raw: str, expected: str) -> None:
    assert parse_money(raw) == Decimal(expected)


@pytest.mark.parametrize("raw", ["", "abc", "1.2.3", "12,34x", "$", "$$5", "5$"])
def test_parse_money_rejects(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_money(raw)


def test_parse_pct() -> None:
    assert parse_pct("6.50") == Decimal("6.50")
    assert parse_pct("5.00%") == Decimal("5.00")
    assert parse_pct(" 5.00 % ") == Decimal("5.00")
    for bad in ("five", "%", "5%%", "5.0.0"):
        with pytest.raises(ValueError):
            parse_pct(bad)


@pytest.mark.parametrize(
    "hostile",
    [
        " " * 50_000 + "x",
        "$" + " " * 50_000 + "x",
        "0" * 50_000 + " " * 50_000 + "%x",
        "1," * 50_000 + "x",
    ],
)
def test_parsers_reject_long_hostile_input_quickly(hostile: str) -> None:
    """CodeQL py/polynomial-redos: parsing must stay linear on adversarial text."""
    start = time.perf_counter()
    for parse in (parse_money, parse_pct):
        with pytest.raises(ValueError):
            parse(hostile)
    assert time.perf_counter() - start < 0.5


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


def test_note_terms_errors_name_the_field() -> None:
    from arial.domain.terms import note_terms_from_fields, parse_bool
    from tests.fixtures_support import note_values

    values = note_values("A")
    with pytest.raises(ValueError, match="missing note fields: principal"):
        note_terms_from_fields({**values, "principal": ""})
    with pytest.raises(ValueError, match="first_payment_date"):
        note_terms_from_fields({**values, "first_payment_date": "1 March"})
    with pytest.raises(ValueError, match="installments"):
        note_terms_from_fields({**values, "installments": "sixty"})
    assert parse_bool("Yes") and not parse_bool("no")
    with pytest.raises(ValueError):
        parse_bool("maybe")


def test_schedule_edge_cases() -> None:
    from arial.domain.schedule import build_schedule, level_payment

    assert level_payment(Decimal("1200.00"), Decimal(0), 12) == Decimal("100.00")
    rows = build_schedule(Decimal("1200.00"), Decimal(0), 12, 12, dt.date(2026, 1, 1))
    assert sum(r.principal for r in rows) == Decimal("1200.00")
    with pytest.raises(ValueError):
        level_payment(Decimal(1000), Decimal(5), 0)
    with pytest.raises(ValueError):
        build_schedule(Decimal(1000), Decimal(5), 0, 12, dt.date(2026, 1, 1))
