"""BR-301 stage rule order, default case dates and time travel."""

from __future__ import annotations

import datetime as dt

from arial.domain.servicing import snapshot
from arial.domain.stage import CaseDates, case_state, stage_of
from tests.fixtures_support import servicing_inputs


def stage(key: str, day: dt.date) -> str:
    schedule, txns, terms, cases = servicing_inputs(key)
    return stage_of(snapshot(schedule, txns, terms, day), case_state(cases, day))


def test_time_travel_loan_c_becomes_delinquent() -> None:
    """04 section 6.4: on 2027-01-12 Loan C is DELINQUENT."""
    assert stage("C", dt.date(2027, 1, 12)) == "DELINQUENT"


def test_case_dates() -> None:
    case = CaseDates(initiated=dt.date(2026, 8, 3), approved=dt.date(2026, 8, 5))
    assert case.state_on(dt.date(2026, 8, 2)) is None
    assert case.state_on(dt.date(2026, 8, 3)) == "PENDING"
    assert case.state_on(dt.date(2026, 8, 5)) == "APPROVED"
    rejected = CaseDates(initiated=dt.date(2026, 8, 3), closed=dt.date(2026, 8, 4))
    assert rejected.state_on(dt.date(2026, 8, 4)) is None
    assert case_state([rejected, case], dt.date(2026, 8, 6)) == "APPROVED"


def test_paid_off_wins_over_everything() -> None:
    schedule, txns, terms, _ = servicing_inputs("J")
    s = snapshot(schedule, txns, terms, dt.date(2026, 12, 15))
    assert stage_of(s, "APPROVED") == "PAID_OFF"


def test_before_funding_is_onboarding() -> None:
    assert stage("D", dt.date(2026, 12, 2)) == "ONBOARDING"
