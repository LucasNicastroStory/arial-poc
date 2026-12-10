"""Invariants of payment application over random ledgers (BR-202, BR-203, BR-205)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st

from arial.domain.schedule import build_schedule
from arial.domain.servicing import ServicingTerms, Txn, snapshot

SCHEDULE = build_schedule(Decimal("50000.00"), Decimal("7.50"), 24, 36, dt.date(2026, 1, 1))
TERMS = ServicingTerms(
    principal=Decimal("50000.00"),
    annual_rate=Decimal("7.50"),
    grace_days=10,
    late_charge_pct=Decimal("5.00"),
    maturity_date=SCHEDULE[-1].due_date,
    funding_date=dt.date(2025, 12, 1),
    default_rate_increment=None,
    balloon=True,
)

txn = st.builds(
    lambda i, n, day, cents, fee: Txn(
        f"t{i}",
        dt.date(2026, 1, 1) + dt.timedelta(days=day),
        "LATE_CHARGE_PAYMENT" if fee else "INSTALLMENT_PAYMENT",
        Decimal(cents) / 100,
        n,
    ),
    st.integers(0, 10_000),
    st.integers(1, 24),
    st.integers(0, 800),
    st.integers(1, 400_000),
    st.booleans(),
)


@settings(max_examples=150, deadline=None)
@given(st.lists(txn, max_size=40, unique_by=lambda t: t.id), st.integers(0, 800))
def test_invariants(txns: list[Txn], day: int) -> None:
    as_of = dt.date(2026, 1, 1) + dt.timedelta(days=day)
    s = snapshot(SCHEDULE, txns, TERMS, as_of)
    for r in s.installments:
        assert Decimal(0) <= r.interest_applied <= r.scheduled.interest
        assert Decimal(0) <= r.principal_applied <= r.scheduled.principal
        assert Decimal(0) <= r.late_charge_paid <= r.late_charge
        assert (r.status in ("PAID", "PAID_LATE")) == r.fully_paid
    assert s.outstanding + s.principal_repaid == TERMS.principal
    assert s.payoff == s.outstanding + s.unpaid_sched_interest + s.accrued + s.fees_unpaid
    assert s.total_past_due == s.past_due_installments + s.fees_unpaid
    applied_total = sum((a.applied + a.excess for a in s.transactions), Decimal(0))
    assert applied_total == sum((t.amount for t in txns if t.effective_date <= as_of), Decimal(0))
