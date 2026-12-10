"""Outreach, fact check, sending, calls, promises and the timeline (F3 US-14, US-16, US-17)."""

from __future__ import annotations

from typing import Any

import pytest
from sqlalchemy import Engine

from arial.bootstrap import Container
from arial.seed.portfolio import seed_portfolio
from tests.integration.conftest import Api, FakeMailer
from tests.integration.test_alerts import activate_c
from tests.integration.test_loan360 import loan_id

pytestmark = pytest.mark.integration


def contact(api: Api, lid: str, role: str) -> dict[str, Any]:
    return next(c for c in api.get(f"/loans/{lid}/contacts").json() if c["role"] == role)


def alert(api: Api, lid: str, rule: str) -> dict[str, Any]:
    return next(a for a in api.get(f"/loans/{lid}/alerts").json() if a["rule"] == rule)


def test_reach_out_on_al03_sends_and_actions(api: Api, mailer: FakeMailer) -> None:
    lid = activate_c(api)
    rm = api.as_("u-rm-01")
    hannah = contact(api, lid, "BORROWER_PRIMARY")
    al03 = alert(api, lid, "AL-03")
    r = rm.post(
        f"/loans/{lid}/outreach/drafts", json={"contact_id": hannah["id"], "alert_id": al03["id"]}
    )
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["unmatched"] == [] and d["can_send"] and d["to_address"] == hannah["email"]
    for value in ("9,319.66", "1 Dec 2026", "465.98", "9,785.64", "Dana Whitfield"):
        assert value in d["subject"] + d["body"], value
    assert d["body"].startswith("Dear Hannah,")
    sent = rm.post(f"/outreach/{d['id']}/send").json()
    assert sent["status"] == "SENT"
    assert len(mailer.sent) == 1 and mailer.sent[0][0].to_address == hannah["email"]
    assert mailer.sent[0][0].from_name == "Dana Whitfield"
    rm.post(f"/outreach/{d['id']}/send")
    assert len(mailer.sent) == 1  # sending twice sends once
    after = alert(api, lid, "AL-03")
    assert after["status"] == "ACTIONED" and after["outreach_id"] == d["id"]
    comms = api.get(f"/loans/{lid}/communications").json()
    assert comms[0]["channel"] == "EMAIL" and comms[0]["subject"] == d["subject"]
    assert api.get(f"/loans/{lid}").json()["figures"]["last_contact"] == "2026-12-15"
    events = api.as_("u-aud-01").get(f"/loans/{lid}/audit").json()
    drafted = next(e for e in events if e["action"] == "OUTREACH_DRAFTED")
    assert (drafted["actor_id"], drafted["model_id"], drafted["prompt_version"]) == (
        "AG-04",
        "template",
        "ag04-outreach-v1",
    )
    assert {"OUTREACH_SENT", "ALERT_ACTIONED"} <= {e["action"] for e in events}


def test_unmatched_values_block_send_until_fixed_or_confirmed(api: Api, mailer: FakeMailer) -> None:
    lid = activate_c(api)
    rm = api.as_("u-rm-01")
    hannah = contact(api, lid, "BORROWER_PRIMARY")
    d = rm.post(f"/loans/{lid}/outreach/drafts", json={"contact_id": hannah["id"]}).json()
    body = d["body"] + "\n\nWe can accept 9,500.00 by 3 Jan 2027."
    d = rm.patch(f"/outreach/{d['id']}", json={"body": body}).json()
    assert [u["value"] for u in d["unmatched"]] == ["9,500.00", "3 Jan 2027"]
    assert all(u["field"] == "body" for u in d["unmatched"])
    assert d["body"][d["unmatched"][0]["start"] : d["unmatched"][0]["end"]] == "9,500.00"
    blocked = rm.post(f"/outreach/{d['id']}/send")
    assert blocked.status_code == 409 and "9,500.00" in blocked.text and mailer.sent == []
    d = rm.patch(f"/outreach/{d['id']}", json={"confirm": ["9,500.00"]}).json()
    assert [u["value"] for u in d["unmatched"]] == ["3 Jan 2027"] and not d["can_send"]
    d = rm.patch(f"/outreach/{d['id']}", json={"body": body.replace(" by 3 Jan 2027", "")}).json()
    assert d["unmatched"] == [] and d["can_send"] and d["confirmed"] == ["9,500.00"]
    assert rm.post(f"/outreach/{d['id']}/send").status_code == 200
    events = api.as_("u-aud-01").get(f"/loans/{lid}/audit").json()
    confirmed = [e for e in events if e["action"] == "OUTREACH_VALUE_CONFIRMED"]
    assert [(e["actor_id"], e["after"]["value"]) for e in confirmed] == [("u-rm-01", "9,500.00")]


def test_recipients_and_roles(api: Api, clean_db: Engine, container: Container) -> None:
    seed_portfolio(clean_db, container)
    a = loan_id(api, "4100-0231")
    b = loan_id(api, "4100-0388")
    rm = api.as_("u-rm-01")
    other = contact(api, b, "BORROWER_PRIMARY")
    r = rm.post(f"/loans/{a}/outreach/drafts", json={"contact_id": other["id"]})
    assert r.status_code == 422  # not a contact on this loan (FR-311)
    lender = contact(api, a, "NOTICE_LENDER")
    if not lender["email"]:
        assert (
            rm.post(f"/loans/{a}/outreach/drafts", json={"contact_id": lender["id"]}).status_code
            == 422
        )
    elena = contact(api, a, "BORROWER_PRIMARY")
    assert (
        api.post(f"/loans/{a}/outreach/drafts", json={"contact_id": elena["id"]}).status_code == 403
    )


def test_calls_promises_and_broken_promise(api: Api) -> None:
    lid = activate_c(api)
    rm = api.as_("u-rm-01")
    hannah = contact(api, lid, "BORROWER_PRIMARY")
    al07 = alert(api, lid, "AL-07")
    r = rm.post(
        f"/loans/{lid}/calls",
        json={
            "outcome": "REACHED",
            "notes": "Wants to discuss renewal in January",
            "contact_id": hannah["id"],
            "alert_id": al07["id"],
        },
    )
    assert r.status_code == 201, r.text
    assert alert(api, lid, "AL-07")["status"] == "ACTIONED"
    bad = rm.post(f"/loans/{lid}/calls", json={"outcome": "PROMISE_TO_PAY", "notes": "x"})
    assert bad.status_code == 422
    ok = rm.post(
        f"/loans/{lid}/calls",
        json={
            "outcome": "PROMISE_TO_PAY",
            "notes": "Will pay the arrears",
            "contact_id": hannah["id"],
            "promise_date": "2026-12-20",
            "promise_amount": "9,785.64",
        },
    )
    assert ok.status_code == 201 and ok.json()["promise_amount"] == "9785.64"
    assert not any(a["rule"] == "AL-09" for a in api.get(f"/loans/{lid}/alerts").json())
    api.put("/system/as-of", json={"as_of": "2026-12-21"})
    al09 = alert(api, lid, "AL-09")
    assert al09["status"] == "OPEN" and "9,785.64" in al09["reason"]
    timeline = api.get(f"/loans/{lid}/timeline").json()
    calls = [e for e in timeline["events"] if e["kind"] == "CALL"]
    assert any("Promised 9,785.64 by 20 Dec 2026" in (e["detail"] or "") for e in calls)


def test_timeline_and_last_contact_for_loan_b(
    api: Api, clean_db: Engine, container: Container
) -> None:
    seed_portfolio(clean_db, container)
    b = loan_id(api, "4100-0388")
    t = api.get(f"/loans/{b}/timeline").json()
    assert [p["stage"] for p in t["stages"]] == [
        "ONBOARDING",
        "PERFORMING",
        "EARLY_DELINQUENCY",
        "PERFORMING",
        "EARLY_DELINQUENCY",
        "PERFORMING",
        "EARLY_DELINQUENCY",
        "DELINQUENT",
        "DEFAULT_REVIEW",
    ]
    assert t["stages"][0]["start"] == "2025-06-02" and t["stages"][-1]["end"] is None
    kinds = [e["kind"] for e in t["events"]]
    assert kinds.count("EMAIL") == 2 and kinds.count("CALL") == 2
    assert "FUNDED" in kinds and "PAST_DUE" in kinds and "STAGE" in kinds
    assert api.get(f"/loans/{b}").json()["figures"]["last_contact"] == "2026-11-04"
