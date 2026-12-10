"""Open alerts for all sixteen loans as of 2026-12-15 equal the fixture (F3 SC-001, BR-302)."""

from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal
from typing import Any

import pytest

from arial.domain.alerts import AlertInputs, ApprovedCase, Promise, evaluate
from arial.domain.servicing import snapshot
from arial.domain.stage import case_state, stage_of
from tests.fixtures_support import KEYS, SEED, expected_values, recording, servicing_inputs

D = dt.date(2026, 12, 15)
EXPECTED = expected_values()


def promises(key: str) -> tuple[Promise, ...]:
    activity = json.loads((SEED / "activity.json").read_text(encoding="utf-8")).get(key, [])
    out = []
    for a in activity:
        if a.get("outcome") == "PROMISE_TO_PAY":
            p = a["promise"]
            out.append(
                Promise(
                    "PTP",
                    dt.date.fromisoformat(a["date"]),
                    dt.date.fromisoformat(p["date"]),
                    Decimal(p["amount"]),
                )
            )
    return tuple(out)


def insurance_expiry(key: str) -> dt.date | None:
    try:
        fields = recording(key, "INSURANCE_CERTIFICATE")["ag02_extraction"]["fields"]
    except FileNotFoundError:
        return None
    value = next((f["value"] for f in fields if f["key"] == "expiry_date"), None)
    return dt.date.fromisoformat(value) if value else None


def inputs(key: str, day: dt.date = D) -> AlertInputs:
    schedule, txns, terms, cases = servicing_inputs(key)
    snap = snapshot(schedule, txns, terms, day)
    state = case_state(cases, day)
    approved = None
    raw = json.loads((SEED / "default_cases.json").read_text(encoding="utf-8")).get(key)
    if raw and raw.get("approved"):
        approved = ApprovedCase("case", dt.date.fromisoformat(raw["approved"]), "noticeSent" in raw)
    return AlertInputs(
        as_of=day,
        snap=snap,
        stage=stage_of(snap, state),
        txns=tuple(txns or ()),
        funding_date=terms.funding_date,
        activated_on=D,
        insurance_expiry=insurance_expiry(key),
        case_state=state,
        approved_case=approved,
        promises=promises(key),
    )


def as_fixture(key: str, day: dt.date = D) -> list[dict[str, Any]]:
    return [
        {
            "rule": h.rule,
            "anchor": h.anchor,
            "due": h.due.isoformat(),
            "severity": h.severity,
            "owner": h.owner,
        }
        for h in evaluate(inputs(key, day))
    ]


@pytest.mark.parametrize("key", KEYS)
def test_alerts_match_fixture(key: str) -> None:
    def order(a: dict[str, Any]) -> tuple[str, str]:
        return (a["rule"], a["anchor"])

    assert sorted(as_fixture(key), key=order) == sorted(EXPECTED[key]["alerts"], key=order)


def test_time_travel_loan_c() -> None:
    """04 section 6.4: on 2027-01-12 Loan C has AL-04 and AL-07."""
    rules = {(a["rule"], a["anchor"]) for a in as_fixture("C", dt.date(2027, 1, 12))}
    assert rules == {("AL-04", "57"), ("AL-07", "2027-03-01")}


def test_time_travel_loan_a_keeps_insurance_alert() -> None:
    rules = [a["rule"] for a in as_fixture("A", dt.date(2027, 1, 12))]
    assert rules == ["AL-08"]


def test_reasons_carry_the_figures() -> None:
    hits = {h.rule: h for h in evaluate(inputs("C"))}
    assert "14 days past due since 1 Dec 2026" in hits["AL-03"].reason
    assert "9,785.64" in hits["AL-03"].reason
    assert "Balloon payment of 1,079,183.97" in hits["AL-07"].reason


def test_al10_opens_after_approval_until_the_notice_is_sent() -> None:
    i = inputs("B")
    pending = AlertInputs(
        **{**i.__dict__, "case_state": "APPROVED", "approved_case": ApprovedCase("c1", D, False)}
    )
    rules = [h.rule for h in evaluate(pending)]
    assert "AL-10" in rules and "AL-06" not in rules
    sent = AlertInputs(**{**pending.__dict__, "approved_case": ApprovedCase("c1", D, True)})
    assert "AL-10" not in [h.rule for h in evaluate(sent)]


def test_promise_kept_does_not_fire() -> None:
    i = inputs("K")
    from arial.domain.servicing import Txn

    paid = (
        *i.txns,
        Txn("pay", dt.date(2026, 12, 1), "INSTALLMENT_PAYMENT", Decimal("28769.06"), 25),
    )
    kept = AlertInputs(**{**i.__dict__, "txns": paid})
    assert "AL-09" not in [h.rule for h in evaluate(kept)]
