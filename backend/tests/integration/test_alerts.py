"""Alerts through the API: fixture parity, work queues, time travel, snooze, dismiss (F3)."""

from __future__ import annotations

from typing import Any

import pytest
from sqlalchemy import Engine, text

from arial.bootstrap import Container
from arial.seed.portfolio import seed_portfolio
from tests.fixtures_support import SEEDED, expected_values
from tests.integration.conftest import Api
from tests.integration.test_activation import resolve_c
from tests.integration.test_loan360 import loan_id

pytestmark = pytest.mark.integration
EXPECTED = expected_values()


@pytest.fixture
def seeded(api: Api, clean_db: Engine, container: Container) -> Api:
    seed_portfolio(clean_db, container)
    return api


def open_alerts(api: Api, lid: str) -> list[dict[str, Any]]:
    return [a for a in api.get(f"/loans/{lid}/alerts").json() if a["status"] == "OPEN"]


def key(a: dict[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        a["rule"],
        a["anchor"],
        a["due"] if "due" in a else a["due_on"],
        a["severity"],
        a["owner"] if "owner" in a else a["owner_role"],
    )


def activate_c(api: Api) -> str:
    iid = api.to_review("C")["id"]
    resolve_c(api, iid)
    return str(api.post(f"/intakes/{iid}/activate").json()["id"])


def test_seeded_alerts_match_the_fixture(seeded: Api) -> None:
    for k in SEEDED:
        lid = loan_id(seeded, EXPECTED[k]["loanNumber"])
        got = sorted(key(a) for a in open_alerts(seeded, lid))
        want = sorted(key(a) for a in EXPECTED[k]["alerts"])
        if k == "K":  # the promise anchor is the call's id, "PTP" in the fixture
            got = [(r, "PTP" if r == "AL-09" else a, d, s, o) for r, a, d, s, o in got]
        assert got == want, k


def test_work_queues_by_role_sorted_by_severity_then_due(seeded: Api) -> None:
    rm = seeded.as_("u-rm-01").get("/alerts").json()
    assert {(a["rule"], a["loan_number"]) for a in rm} == {
        ("AL-08", "4100-0231"),
        ("AL-01", "4100-0452"),
        ("AL-07", "4100-0076"),
        ("AL-08", "4100-0141"),
    }
    col = seeded.as_("u-col-01").get("/alerts").json()
    assert [a["severity"] for a in col][:2] == ["CRITICAL", "CRITICAL"]
    assert {(a["rule"], a["loan_number"]) for a in col} == {
        ("AL-06", "4100-0388"),
        ("AL-06", "4100-0197"),
        ("AL-04", "4100-0264"),
        ("AL-05", "4100-0333"),
        ("AL-09", "4100-0333"),
    }
    b = next(a for a in col if a["loan_number"] == "4100-0388")
    assert "105 days past due" in b["reason"] and "161,364.38" in b["reason"]
    assert b["recommended_action"] == "Review for default" and b["stage"] == "DEFAULT_REVIEW"
    assert seeded.as_("u-co-01").get("/alerts").status_code == 403
    rows = {r["loan_number"]: r for r in seeded.get("/loans").json()["rows"]}
    assert rows["4100-0333"]["open_alerts"] == 2 and rows["4100-0022"]["open_alerts"] == 0
    assert len(seeded.get("/loans?has_alerts=true").json()["rows"]) == 8  # all but F and J


def test_re_evaluation_never_duplicates(seeded: Api, clean_db: Engine) -> None:
    with clean_db.connect() as conn:
        before = conn.scalar(text("SELECT count(*) FROM alerts"))
    for _ in range(3):
        assert seeded.post("/alerts/evaluate").json()["loans"] == 10
    with clean_db.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM alerts")) == before


def test_time_travel_supersedes_and_reopens(api: Api) -> None:
    lid = activate_c(api)
    rules = {(a["rule"], a["anchor"]) for a in open_alerts(api, lid)}
    assert rules == {("AL-03", "57"), ("AL-07", "2027-03-01")}
    api.put("/system/as-of", json={"as_of": "2027-01-12"})
    by = {a["rule"]: a for a in api.get(f"/loans/{lid}/alerts").json()}
    assert by["AL-04"]["status"] == "OPEN" and by["AL-03"]["status"] == "SUPERSEDED"
    assert by["AL-07"]["status"] == "OPEN"
    api.put("/system/as-of", json={"as_of": "2026-12-15"})
    by = {a["rule"]: a for a in api.get(f"/loans/{lid}/alerts").json()}
    assert by["AL-03"]["status"] == "OPEN" and by["AL-04"]["status"] == "RESOLVED"
    events = [e["action"] for e in api.as_("u-aud-01").get(f"/loans/{lid}/audit").json()]
    assert "ALERT_SUPERSEDED" in events and "ALERT_REOPENED" in events


def test_snooze_and_dismiss_rules(seeded: Api) -> None:
    rm, col = seeded.as_("u-rm-01"), seeded.as_("u-col-01")
    a_ins = next(a for a in rm.get("/alerts").json() if a["loan_number"] == "4100-0231")
    b_crit = next(a for a in col.get("/alerts").json() if a["loan_number"] == "4100-0388")
    body = {"until": "2026-12-20", "reason": "Agent says renewal is in hand"}
    assert col.post(f"/alerts/{a_ins['id']}/snooze", json=body).status_code == 403
    assert (
        rm.post(f"/alerts/{a_ins['id']}/snooze", json={**body, "until": "2026-12-15"}).status_code
        == 422
    )
    r = rm.post(f"/alerts/{a_ins['id']}/snooze", json=body)
    assert r.status_code == 200 and r.json()["status"] == "SNOOZED"
    assert col.post(f"/alerts/{b_crit['id']}/dismiss", json={"reason": "No"}).status_code == 422
    late = {"until": "2026-12-23", "reason": "Waiting for counsel"}
    assert col.post(f"/alerts/{b_crit['id']}/snooze", json=late).status_code == 422
    ok = col.post(f"/alerts/{b_crit['id']}/snooze", json={**late, "until": "2026-12-22"})
    assert ok.status_code == 200
    g = next(a for a in col.get("/alerts").json() if a["loan_number"] == "4100-0264")
    d = col.post(f"/alerts/{g['id']}/dismiss", json={"reason": "Handled by phone"})
    assert d.json()["status"] == "DISMISSED"
    seeded.put("/system/as-of", json={"as_of": "2026-12-21"})
    again = {a["id"]: a for a in rm.get("/alerts").json()}
    assert again[a_ins["id"]]["status"] == "OPEN"  # the snooze ended
    seeded.put("/system/as-of", json={"as_of": "2026-12-15"})
    after = {a["id"]: a["status"] for a in col.get(f"/loans/{g['loan_id']}/alerts").json()}
    assert after[g["id"]] == "DISMISSED"  # people's decisions are never reopened
