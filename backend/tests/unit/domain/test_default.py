"""Default eligibility, evidence and notice from the fixture (F4: BR-401, BR-404, FR-402)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

import pytest

from arial.domain.default import (
    FOOTER,
    RESERVATION,
    Evidence,
    Party,
    eligibility,
    evidence,
    notice,
)
from arial.domain.servicing import snapshot
from arial.domain.stage import case_state, stage_of
from tests.fixtures_support import servicing_inputs

D = dt.date(2026, 12, 15)
BORROWER = Party("Saguaro Ridge Logistics LLC", None, "1 Example Way, Phoenix, AZ", None)
GUARANTOR = Party("Guarantor Name", None, "2 Example Way, Phoenix, AZ", "g@example.example")


def b_evidence(day: dt.date = D) -> tuple[str, Evidence]:
    schedule, txns, terms, cases = servicing_inputs("B")
    snap = snapshot(schedule, txns, terms, day)
    stage = stage_of(snap, case_state(cases, day))
    return stage, evidence(snap, stage, 10, BORROWER, (GUARANTOR,))


@pytest.mark.parametrize(
    ("stage", "live", "ok"),
    [
        ("DEFAULT_REVIEW", False, True),
        ("DEFAULT_REVIEW", True, False),
        ("DELINQUENT", False, False),
        ("IN_DEFAULT", False, False),
        ("PERFORMING", False, False),
    ],
)
def test_eligibility(stage: str, live: bool, ok: bool) -> None:
    got, why = eligibility(stage, live)
    assert got is ok and why
    if not ok and not live:
        assert stage in why


def test_loan_b_evidence_matches_section_6_2() -> None:
    stage, ev = b_evidence()
    assert stage == "DEFAULT_REVIEW"
    j: dict[str, Any] = ev.to_json()
    assert j["dpd"] == 105 and [x["number"] for x in j["lines"]] == [15, 16, 17, 18]
    assert (j["installments_amount"], j["late_charges"], j["total"]) == (
        "150106.40",
        "11257.98",
        "161364.38",
    )
    assert (j["cure_days"], j["default_rate"]) == (10, "13.10")
    assert j["borrower_notice"]["name"] == BORROWER.name and len(j["guarantors"]) == 1


def test_notice_carries_every_br_404_element() -> None:
    _, ev = b_evidence()
    n = notice(
        ev,
        draft=False,
        borrower_name="Saguaro Ridge Logistics LLC",
        lender_name="Demo Bank",
        lender_address="10 Lender St",
        loan_number="4100-0388",
        note_date=dt.date(2023, 8, 1),
        original_principal=Decimal("1500000.00"),
        signer_name="Priya Raman",
    )
    j: dict[str, Any] = n.to_json()
    assert j["notice_date"] == "2026-12-15" and not j["draft"]
    assert j["borrower_address"] == BORROWER.address and j["copies"] == [GUARANTOR.to_json()]
    assert (j["total"], j["late_charges"], j["default_rate"]) == ("161364.38", "11257.98", "13.10")
    assert j["reservation"] == RESERVATION and j["footer"] == FOOTER
    assert (j["signer_name"], j["signer_title"]) == ("Priya Raman", "Credit Officer")
    assert n.rows()[0][0] == "15" and n.rows()[-1][0] == "18"
    assert all(r[2].count(",") >= 1 for r in n.rows())  # display amounts are grouped


def test_notice_without_a_borrower_notice_address_says_so() -> None:
    schedule, txns, terms, _ = servicing_inputs("B")
    snap = snapshot(schedule, txns, terms, D)
    ev = evidence(snap, "DEFAULT_REVIEW", None, None, ())
    n = notice(
        ev,
        draft=True,
        borrower_name="X",
        lender_name="Y",
        lender_address="Z",
        loan_number="1",
        note_date=None,
        original_principal=Decimal("1"),
        signer_name="Credit officer, on approval",
    )
    j: dict[str, Any] = n.to_json()
    assert j["borrower_address"] == "Address on file" and j["copies"] == []
    assert j["cure_days"] is None and j["note_date"] is None and j["draft"]
    assert ev.to_json()["borrower_notice"] is None
