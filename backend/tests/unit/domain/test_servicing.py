"""BR-202 payment application and BR-203 status boundaries on a small synthetic loan."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from arial.domain.schedule import build_schedule
from arial.domain.servicing import ServicingTerms, Txn, bucket_for, snapshot

D = dt.date
SCHEDULE = build_schedule(Decimal("12000.00"), Decimal("6.00"), 12, 12, D(2026, 1, 1))
TERMS = ServicingTerms(
    principal=Decimal("12000.00"),
    annual_rate=Decimal("6.00"),
    grace_days=10,
    late_charge_pct=Decimal("5.00"),
    maturity_date=D(2026, 12, 1),
    funding_date=D(2025, 12, 1),
    default_rate_increment=Decimal("4.00"),
    balloon=False,
)
PMT = SCHEDULE[0].payment


def pay(n: int, day: dt.date, amount: Decimal = PMT, kind: str = "INSTALLMENT_PAYMENT") -> Txn:
    return Txn(f"t{n}-{day}-{amount}-{kind}", day, kind, amount, n)


def test_payment_after_as_of_is_ignored() -> None:
    s = snapshot(SCHEDULE, [pay(1, D(2026, 1, 20))], TERMS, D(2026, 1, 15))
    assert s.installments[0].status == "PAST_DUE"
    assert s.transactions == ()


def test_last_day_of_grace_is_on_time_and_next_day_is_late() -> None:
    on_time = snapshot(SCHEDULE, [pay(1, D(2026, 1, 11))], TERMS, D(2026, 2, 1))
    late = snapshot(SCHEDULE, [pay(1, D(2026, 1, 12))], TERMS, D(2026, 2, 1))
    assert on_time.installments[0].status == "PAID" and on_time.fees_assessed == Decimal("0.00")
    assert late.installments[0].status == "PAID_LATE"
    assert late.installments[0].days_late == 11
    assert late.fees_assessed == (PMT * Decimal("0.05")).quantize(Decimal("0.01"))


def test_due_today_and_upcoming() -> None:
    s = snapshot(SCHEDULE, [], TERMS, D(2026, 1, 1))
    assert [r.status for r in s.installments[:2]] == ["DUE_TODAY", "UPCOMING"]
    assert s.dpd == 0 and s.next is not None and s.next.number == 1


def test_partial_payment_applies_interest_first() -> None:
    s = snapshot(SCHEDULE, [pay(1, D(2026, 1, 1), Decimal("70.00"))], TERMS, D(2026, 1, 5))
    row = s.installments[0]
    assert row.status == "PARTIALLY_PAID"
    assert row.interest_applied == Decimal("60.00") and row.principal_applied == Decimal("10.00")
    assert s.past_due_installments == PMT - Decimal("70.00")
    assert s.dpd == 4 and s.bucket == "1-29"


def test_overpayment_is_a_data_issue_and_not_moved() -> None:
    s = snapshot(SCHEDULE, [pay(1, D(2026, 1, 1), PMT + Decimal("5.00"))], TERMS, D(2026, 1, 5))
    assert s.installments[0].status == "PAID"
    assert s.installments[1].applied == Decimal("0.00")
    assert len(s.issues) == 1 and "Overpayment of 5.00" in s.issues[0].message


def test_late_charge_payment_is_capped_at_the_charge() -> None:
    txns = [
        pay(1, D(2026, 1, 20)),
        pay(1, D(2026, 1, 25), Decimal("100.00"), "LATE_CHARGE_PAYMENT"),
    ]
    s = snapshot(SCHEDULE, txns, TERMS, D(2026, 2, 1))
    charge = s.installments[0].late_charge
    assert s.fees_paid == charge and s.fees_unpaid == Decimal("0.00")
    assert len(s.issues) == 1


def test_unknown_installment_is_a_data_issue() -> None:
    s = snapshot(SCHEDULE, [pay(99, D(2026, 1, 1))], TERMS, D(2026, 1, 5))
    assert s.issues[0].message == "Installment 99 does not exist."


def test_no_ledger_means_everything_due_is_past_due() -> None:
    s = snapshot(SCHEDULE, None, TERMS, D(2026, 3, 15))
    assert not s.ledger_found
    assert [r.number for r in s.past_due] == [1, 2, 3]
    assert s.dpd == 73


def test_before_funding_nothing_is_due() -> None:
    s = snapshot(SCHEDULE, [], TERMS, D(2025, 12, 10))
    assert s.due_count == 0 and s.days_since_due == 9
    assert s.accrued == s.per_diem * 9


@pytest.mark.parametrize(
    ("dpd", "bucket"),
    [(0, "CURRENT"), (1, "1-29"), (29, "1-29"), (30, "30-59"), (60, "60-89"), (90, "90+")],
)
def test_buckets(dpd: int, bucket: str) -> None:
    assert bucket_for(dpd) == bucket


def test_balloon_final_installment_has_no_late_charge() -> None:
    schedule = build_schedule(Decimal("100000.00"), Decimal("6.00"), 3, 60, D(2026, 1, 1))
    terms = ServicingTerms(
        **{
            **TERMS.__dict__,
            "principal": Decimal("100000.00"),
            "balloon": True,
            "maturity_date": D(2026, 3, 1),
        }
    )
    s = snapshot(schedule, [], terms, D(2026, 6, 1))
    assert [r.late_charge > 0 for r in s.installments] == [True, True, False]
    assert s.final.balloon


def test_unknown_transaction_type_is_a_data_issue() -> None:
    s = snapshot(SCHEDULE, [pay(1, D(2026, 1, 1), kind="REVERSAL")], TERMS, D(2026, 1, 5))
    assert s.issues[0].message == "Unknown transaction type REVERSAL."
    assert s.installments[0].applied == Decimal("0.00")
