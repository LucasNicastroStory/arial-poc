"""BR-201 properties over generated loans."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st

from arial.domain.schedule import build_schedule

principals = st.integers(min_value=10_000_00, max_value=50_000_000_00).map(
    lambda c: Decimal(c) / 100
)
rates = st.integers(min_value=0, max_value=1500).map(lambda bp: Decimal(bp) / 100)


@settings(max_examples=150, deadline=None)
@given(
    principal=principals,
    rate=rates,
    amort=st.integers(min_value=12, max_value=360),
    data=st.data(),
)
def test_schedule_properties(
    principal: Decimal, rate: Decimal, amort: int, data: st.DataObject
) -> None:
    n = data.draw(st.integers(min_value=1, max_value=amort))
    rows = build_schedule(principal, rate, n, amort, dt.date(2025, 1, 1))
    assert len(rows) == n
    assert sum(r.principal for r in rows) == principal
    assert rows[-1].closing_balance == 0
    for r in rows:
        assert r.closing_balance >= 0
        assert r.opening_balance - r.principal == r.closing_balance
        assert r.payment == r.interest + r.principal
        if r.payment:
            assert abs(r.interest_pct + r.principal_pct - 100) <= Decimal("0.01")
