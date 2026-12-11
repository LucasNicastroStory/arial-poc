"""Every figure in expected_values_2026-12-15.json for all sixteen loans.

SC-001; BR-202 to BR-208 and BR-301.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

import pytest

from arial.domain.servicing import AppliedInstallment, snapshot
from arial.domain.stage import case_state, stage_history, stage_of
from tests.fixtures_support import KEYS, expected_values, servicing_inputs

AS_OF = dt.date(2026, 12, 15)
EXPECTED = expected_values()


def _m(x: Decimal | None) -> str | None:
    return None if x is None else f"{x:.2f}"


def _inst(r: AppliedInstallment) -> dict[str, Any]:
    s = r.scheduled
    return {
        "k": r.number,
        "due": r.due_date.isoformat(),
        "payment": _m(r.payment),
        "interest": _m(s.interest),
        "principal": _m(s.principal),
        "ip": _m(s.interest_pct),
        "pp": _m(s.principal_pct),
    }


def computed(key: str) -> dict[str, Any]:
    schedule, txns, terms, cases = servicing_inputs(key)
    s = snapshot(schedule, txns, terms, AS_OF)
    first = _inst(s.first)
    first.pop("k")
    first.pop("due")
    return {
        "pmt": _m(schedule[0].payment),
        "dueCount": s.due_count,
        "dpd": s.dpd,
        "bucket": s.bucket,
        "pastDue": [r.number for r in s.past_due],
        "pastDueInstallments": _m(s.past_due_installments),
        "feesAssessed": _m(s.fees_assessed),
        "feesPaid": _m(s.fees_paid),
        "feesUnpaid": _m(s.fees_unpaid),
        "totalPastDue": _m(s.total_past_due),
        "late12": s.late12,
        "outstanding": _m(s.outstanding),
        "principalRepaid": _m(s.principal_repaid),
        "pctRepaid": _m(s.pct_repaid),
        "unpaidSchedInterest": _m(s.unpaid_sched_interest),
        "perDiem": _m(s.per_diem),
        "daysSinceDue": s.days_since_due,
        "accrued": _m(s.accrued),
        "payoff": _m(s.payoff),
        "next": _inst(s.next) if s.next else None,
        "first": first,
        "final": {
            "k": s.final.number,
            "due": s.final.due_date.isoformat(),
            "payment": _m(s.final.payment),
            "balloon": s.final.balloon,
        },
        "totalInterest": _m(s.total_interest),
        "totalPayments": _m(s.total_payments),
        "daysToMaturity": s.days_to_maturity,
        "defaultRate": _m(s.default_rate),
        "stage": stage_of(s, case_state(cases, AS_OF)),
        "history": [
            [st, d.isoformat()] for st, d in stage_history(schedule, txns, terms, cases, AS_OF)
        ],
    }


@pytest.mark.parametrize("key", KEYS)
def test_snapshot_matches_expected_values(key: str) -> None:
    got = computed(key)
    want = {k: EXPECTED[key][k] for k in got}
    assert got == want


@pytest.mark.parametrize("key", KEYS)
def test_seed_ledger_has_no_data_issues(key: str) -> None:
    schedule, txns, terms, _ = servicing_inputs(key)
    assert snapshot(schedule, txns, terms, AS_OF).issues == ()


def test_loan_c_statuses_for_demo_step_8() -> None:
    schedule, txns, terms, _ = servicing_inputs("C")
    rows = {r.number: r for r in snapshot(schedule, txns, terms, AS_OF).installments}
    assert (
        rows[50].status == "PAID_LATE"
        and rows[50].days_late is not None
        and rows[50].days_late > 10
    )
    assert rows[57].status == "PAST_DUE"
    assert rows[60].balloon and rows[60].status == "UPCOMING"
    assert rows[60].late_charge == Decimal("0.00")


def test_every_stage_is_present_among_seeded_loans() -> None:
    stages = {computed(k)["stage"] for k in "ABDEFGHIJK"}
    assert len(stages) == 9
