"""Default management: preview, maker-checker, notice, alerts, withdraw, notice sent (F4)."""

from __future__ import annotations

import datetime as dt
import io
import uuid
from typing import Any

import pdfplumber
import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from arial.adapters.clock.fixed import FixedClock
from arial.adapters.db.models import User
from arial.api.services import default_service
from arial.application.errors import Forbidden
from arial.bootstrap import Container
from arial.config import Settings
from arial.domain.default import FOOTER
from tests.integration.conftest import AUD, CO, COL, RM, Api
from tests.integration.test_alerts import seeded  # noqa: F401  (fixture)
from tests.integration.test_loan360 import loan_id

pytestmark = pytest.mark.integration

LB, LG, LH, LI = "4100-0388", "4100-0264", "4100-0197", "4100-0141"
REASON = "105 days past due, four installments missed, no workable plan from the borrower."


def preview(api: Api, number: str) -> dict[str, Any]:
    r = api.get(f"/loans/{loan_id(api, number)}/default-cases/preview")
    assert r.status_code == 200, r.text
    body: dict[str, Any] = r.json()
    return body


def initiate_b(api: Api) -> dict[str, Any]:
    r = api.as_(COL).post(f"/loans/{loan_id(api, LB)}/default-cases", json={"reason": REASON})
    assert r.status_code == 201, r.text
    body: dict[str, Any] = r.json()
    return body


def alerts(api: Api, number: str) -> dict[str, dict[str, Any]]:
    rows = api.get(f"/loans/{loan_id(api, number)}/alerts").json()
    return {a["rule"]: a for a in rows}


def test_preview_for_b_has_the_section_6_2_values(seeded: Api) -> None:  # noqa: F811
    p = preview(seeded, LB)
    assert p["eligible"] and p["stage"] == "DEFAULT_REVIEW" and p["cases"] == []
    ev = p["evidence"]
    assert ev["dpd"] == 105 and [x["number"] for x in ev["lines"]] == [15, 16, 17, 18]
    assert ev["installments_amount"] == "150106.40"
    assert (ev["late_charges"], ev["total"]) == ("11257.98", "161364.38")
    assert (ev["cure_days"], ev["default_rate"]) == (10, "13.10")
    assert ev["borrower_notice"]["address"] and len(ev["guarantors"]) >= 1
    n = p["notice"]
    assert n["draft"] and n["loan_number"] == LB and n["total"] == "161364.38"
    assert n["copies"] == ev["guarantors"]
    assert "reserves" in n["reservation"].lower()


def test_only_default_review_loans_without_a_live_case_are_eligible(seeded: Api) -> None:  # noqa: F811
    g = preview(seeded, LG)
    assert not g["eligible"] and "DELINQUENT" in g["why"]
    r = seeded.as_(COL).post(f"/loans/{loan_id(seeded, LG)}/default-cases", json={"reason": REASON})
    assert r.status_code == 409 and "BR-401" in r.text
    h = preview(seeded, LH)
    assert not h["eligible"] and [c["status"] for c in h["cases"]] == ["PENDING_APPROVAL"]
    i = preview(seeded, LI)
    assert not i["eligible"] and i["stage"] == "IN_DEFAULT"
    short = seeded.as_(COL).post(
        f"/loans/{loan_id(seeded, LB)}/default-cases", json={"reason": " "}
    )
    assert short.status_code == 422


def test_initiate_then_the_initiator_cannot_decide(seeded: Api) -> None:  # noqa: F811
    case = initiate_b(seeded)
    assert case["status"] == "PENDING_APPROVAL" and case["stage"] == "DEFAULT_PENDING_APPROVAL"
    assert case["initiated_by"] == COL and case["initiated_by_name"] == "Tomas Herrera"
    assert case["evidence_at_initiation"]["total"] == "161364.38"
    assert case["notice"]["draft"]
    again = seeded.as_(COL).post(
        f"/loans/{loan_id(seeded, LB)}/default-cases", json={"reason": REASON}
    )
    assert again.status_code == 409  # one live case per loan
    no = seeded.as_(COL).post(
        f"/default-cases/{case['id']}/decision", json={"decision": "APPROVE", "reason": ""}
    )
    assert no.status_code == 403
    queue = seeded.as_(CO).get("/default-cases", params={"status": "PENDING_APPROVAL"}).json()
    assert [c["loan_number"] for c in queue] == [LH, LB]  # oldest first
    assert seeded.get(f"/loans/{loan_id(seeded, LB)}").json()["stage"] == "DEFAULT_PENDING_APPROVAL"
    assert alerts(seeded, LB)["AL-06"]["status"] == "OPEN"  # stays open until approval


def test_service_refuses_a_decision_by_the_initiator(
    seeded: Api,  # noqa: F811
    clean_db: Engine,
    container: Container,
) -> None:
    case = initiate_b(seeded)
    with Session(clean_db) as session:
        svc = default_service(session, container, FixedClock(dt.date(2026, 12, 15)), Settings())
        both = User(id=COL, name="Tomas Herrera", role="credit_officer", email="t@x.example")
        with pytest.raises(Forbidden, match="BR-402"):
            svc.decide(uuid.UUID(case["id"]), "APPROVE", "", both)


def test_approval_moves_to_in_default_with_a_notice_and_alerts(seeded: Api) -> None:  # noqa: F811
    lid = loan_id(seeded, LB)
    assert alerts(seeded, LB)["AL-06"]["status"] == "OPEN"
    case = initiate_b(seeded)
    key = {"Idempotency-Key": str(uuid.uuid4())}
    r = seeded.as_(CO).post(
        f"/default-cases/{case['id']}/decision",
        json={"decision": "APPROVE", "reason": "Evidence complete."},
        headers=key,
    )
    assert r.status_code == 200, r.text
    done = r.json()
    assert done["status"] == "APPROVED" and done["decided_by_name"] == "Priya Raman"
    assert done["decided_on"] == "2026-12-15" and done["stage"] == "IN_DEFAULT"
    n = done["notice"]
    assert not n["draft"] and n["notice_date"] == "2026-12-15" and n["signer_name"] == "Priya Raman"
    replay = seeded.as_(CO).post(
        f"/default-cases/{case['id']}/decision",
        json={"decision": "APPROVE", "reason": "Evidence complete."},
        headers=key,
    )
    assert replay.json() == done
    assert seeded.get(f"/loans/{lid}").json()["stage"] == "IN_DEFAULT"
    by_rule = alerts(seeded, LB)
    assert by_rule["AL-06"]["status"] == "SUPERSEDED"
    assert by_rule["AL-10"]["status"] == "OPEN" and by_rule["AL-10"]["due_on"] == "2026-12-17"
    assert by_rule["AL-10"]["anchor"] == case["id"]
    open_rules = {k for k, a in by_rule.items() if a["status"] == "OPEN"}
    assert not open_rules & {"AL-03", "AL-04", "AL-05", "AL-06", "AL-09"}

    docs = seeded.get(f"/loans/{lid}").json()["documents"]
    notice = next(d for d in docs if d["doc_type"] == "NOTICE_OF_DEFAULT")
    assert notice["id"] == done["notice_document_id"]
    assert notice["filename"] == f"Notice_of_Default_{LB}_2026-12-15.pdf"
    pdf = seeded.get(f"/documents/{notice['id']}/file")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    with pdfplumber.open(io.BytesIO(pdf.content)) as doc:
        pages = [p.extract_text() or "" for p in doc.pages]
    text = " ".join(" ".join(pages).split())
    for value in ("161,364.38", "11,257.98", "13.10%", "10 days", LB, "Priya Raman", "DRAFT"):
        assert (value in text) == (value != "DRAFT"), value
    assert all(" ".join(FOOTER.split()) in " ".join(p.split()) for p in pages)
    events = seeded.as_(AUD).get(f"/loans/{lid}/audit").json()
    actions = [e["action"] for e in events]
    assert {"DEFAULT_INITIATED", "DEFAULT_APPROVED", "ALERT_SUPERSEDED", "ALERT_OPENED"} <= set(
        actions
    )


def test_reject_returns_the_loan_to_default_review(seeded: Api) -> None:  # noqa: F811
    case = initiate_b(seeded)
    url = f"/default-cases/{case['id']}/decision"
    blank = seeded.as_(CO).post(url, json={"decision": "REJECT", "reason": ""})
    assert blank.status_code == 422
    r = seeded.as_(CO).post(url, json={"decision": "REJECT", "reason": "Borrower sent a plan."})
    assert r.status_code == 200 and r.json()["status"] == "REJECTED"
    assert r.json()["notice_document_id"] is None
    again = seeded.as_(CO).post(url, json={"decision": "APPROVE", "reason": "x"})
    assert again.status_code == 409 and "BR-403" in again.text
    p = preview(seeded, LB)
    assert p["eligible"] and p["stage"] == "DEFAULT_REVIEW"
    assert alerts(seeded, LB)["AL-06"]["status"] == "OPEN"


def test_withdraw_by_the_initiator_only(seeded: Api) -> None:  # noqa: F811
    case = initiate_b(seeded)
    url = f"/default-cases/{case['id']}/withdraw"
    assert seeded.as_(CO).post(url, json={"reason": "Not mine"}).status_code == 403
    r = seeded.as_(COL).post(url, json={"reason": "Payment arrived."})
    assert r.status_code == 200 and r.json()["status"] == "WITHDRAWN"
    assert seeded.as_(COL).post(url, json={"reason": "Payment arrived."}).status_code == 200
    decided = seeded.as_(CO).post(
        f"/default-cases/{case['id']}/decision", json={"decision": "APPROVE", "reason": ""}
    )
    assert decided.status_code == 409
    assert preview(seeded, LB)["eligible"]


def test_mark_notice_sent_actions_al10(seeded: Api) -> None:  # noqa: F811
    case = initiate_b(seeded)
    url = f"/default-cases/{case['id']}/notice-sent"
    early = seeded.as_(COL).post(url, json={"method": "Certified mail", "sent_on": "2026-12-15"})
    assert early.status_code == 409  # not approved yet
    seeded.as_(CO).post(
        f"/default-cases/{case['id']}/decision", json={"decision": "APPROVE", "reason": ""}
    )
    bad = seeded.as_(COL).post(url, json={"method": "Pigeon", "sent_on": "2026-12-15"})
    assert bad.status_code == 422
    future = seeded.as_(COL).post(url, json={"method": "Certified mail", "sent_on": "2026-12-16"})
    assert future.status_code == 422
    body = {"method": "Certified mail", "sent_on": "2026-12-15"}
    r = seeded.as_(COL).post(url, json=body)
    assert r.status_code == 200, r.text
    assert (r.json()["notice_sent_on"], r.json()["notice_method"]) == (
        "2026-12-15",
        "Certified mail",
    )
    assert seeded.as_(COL).post(url, json=body).status_code == 200  # same again is a no-op
    other = seeded.as_(COL).post(url, json={"method": "Courier", "sent_on": "2026-12-15"})
    assert other.status_code == 409
    al10 = alerts(seeded, LB)["AL-10"]
    assert al10["status"] == "ACTIONED" and al10["actioned_by"] == COL
    assert seeded.as_(RM).post(url, json=body).status_code == 403


def test_seeded_cases_h_pending_and_i_approved_with_notice_sent(seeded: Api) -> None:  # noqa: F811
    cases = {c["loan_number"]: c for c in seeded.get("/default-cases").json()}
    assert cases[LH]["status"] == "PENDING_APPROVAL" and cases[LH]["dpd"] == 132
    assert cases[LI]["status"] == "APPROVED" and cases[LI]["notice_method"] == "Certified mail"
    i = seeded.get(f"/default-cases/{cases[LI]['id']}").json()
    assert i["notice"]["notice_date"] == "2026-08-05" and not i["notice"]["draft"]
    assert i["evidence_at_initiation"]["as_of"] == "2026-08-03"
    assert i["evidence_now"]["as_of"] == "2026-08-05"
    assert "AL-10" not in alerts(seeded, LI) or alerts(seeded, LI)["AL-10"]["status"] != "OPEN"
