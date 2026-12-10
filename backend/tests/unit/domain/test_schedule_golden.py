"""BR-201 golden tests: every package's schedule equals its expected CSV to the cent (SC-003)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from arial.domain.schedule import schedule_for
from arial.domain.terms import note_terms_from_fields
from tests.fixtures_support import KEYS, expected_schedule, note_values


@pytest.mark.parametrize("key", KEYS)
def test_schedule_matches_fixture(key: str) -> None:
    rows = schedule_for(note_terms_from_fields(note_values(key)))
    expected = expected_schedule(key)
    assert len(rows) == len(expected)
    for got, exp in zip(rows, expected, strict=True):
        assert got.number == int(exp["installment"])
        assert got.due_date.isoformat() == exp["due_date"]
        assert got.payment == Decimal(exp["payment"])
        assert got.interest == Decimal(exp["interest"])
        assert got.principal == Decimal(exp["principal"])
        assert got.closing_balance == Decimal(exp["ending_balance"])
        assert got.interest_pct == Decimal(exp["interest_pct"])
        assert got.principal_pct == Decimal(exp["principal_pct"])


def test_loan_c_balloon() -> None:
    rows = schedule_for(note_terms_from_fields(note_values("C")))
    assert rows[0].payment == Decimal("9319.66")
    assert rows[-1].number == 60
    assert rows[-1].payment == Decimal("1079183.97")
    assert rows[-1].due_date.isoformat() == "2027-03-01"
