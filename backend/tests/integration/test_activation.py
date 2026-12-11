"""Activation and decline (US-04, FR-109 to FR-111, SC-004, Constitution I)."""

from __future__ import annotations

import threading
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.fixtures_support import expected_schedule
from tests.integration.conftest import Api

pytestmark = pytest.mark.integration


def resolve_c(api: Api, iid: str) -> None:
    for _, flag in api.open_flags(iid):
        if flag["code"] == "LOW_CONFIDENCE":
            api.resolve(iid, flag["id"], "CONFIRM")
        else:
            api.resolve(iid, flag["id"], "ACCEPT", reason="Same entity, trade name variant")


def test_activate_loan_c(api: Api) -> None:
    iid = api.to_review("C")["id"]
    resolve_c(api, iid)
    r = api.post(f"/intakes/{iid}/activate")
    assert r.status_code == 201, r.text
    loan = r.json()
    assert loan["loan_number"] == "4100-0117" and loan["status"] == "ACTIVE"
    assert loan["ledger_linked"] is True and loan["ledger_found"] is True
    payments = api.get(f"/loans/{loan['id']}/payments").json()
    assert len(payments["transactions"]) == 57
    schedule = api.get(f"/loans/{loan['id']}/schedule").json()["rows"]
    expected = expected_schedule("C")
    assert len(schedule) == 60
    for got, exp in zip(schedule, expected, strict=True):
        assert (got["due_date"], got["payment"], got["interest"], got["principal"]) == (
            exp["due_date"],
            exp["payment"],
            exp["interest"],
            exp["principal"],
        )
    assert schedule[-1]["payment"] == "1079183.97"
    roles = {c["role"] for c in api.get(f"/loans/{loan['id']}/contacts").json()}
    assert roles == {
        "BORROWER_PRIMARY",
        "BORROWER_SECONDARY",
        "SIGNER",
        "NOTICE_BORROWER",
        "NOTICE_LENDER",
        "GUARANTOR",
        "INSURANCE_AGENT",
        "BANK_RM",
    }
    assert len(loan["documents"]) == 7
    assert loan["rm"]["id"] == "u-rm-01"
    assert api.intake(iid)["status"] == "ACTIVE"


def test_no_payment_data_when_ledger_has_no_record(api: Api, clean_db: Engine, container) -> None:  # type: ignore[no-untyped-def]
    container.ledger.get_transactions = lambda n: None
    iid = api.to_review("L")["id"]
    loan = api.post(f"/intakes/{iid}/activate").json()
    assert loan["ledger_linked"] is False and loan["ledger_found"] is False
    schedule = api.get(f"/loans/{loan['id']}/schedule").json()["rows"]
    assert len(schedule) == len(expected_schedule("L"))


def test_duplicate_loan_number_is_refused(api: Api) -> None:
    iid = api.to_review("L")["id"]
    assert api.post(f"/intakes/{iid}/activate").status_code == 201
    from tests.fixtures_support import SEED
    from tests.integration.test_uploads import upload

    manual = api.post("/intakes").json()["id"]
    for p in sorted((SEED / "pdf" / "L").glob("*.pdf")):
        upload(api, manual, p.name, p.read_bytes())
    assert api.submit(manual)["status"] == "DATA_REVIEW"
    r = api.post(f"/intakes/{manual}/activate")
    assert r.status_code == 409 and "4100-0561 already exists" in r.json()["detail"]


def test_activation_happens_once_under_concurrency(api: Api, clean_db: Engine) -> None:
    iid = api.to_review("P")["id"]
    results: list[int] = []
    client: TestClient = api.client

    def go() -> None:
        r = client.post(f"/api/v1/intakes/{iid}/activate", headers={"X-User-Id": "u-ops-01"})
        results.append(r.status_code)

    threads = [threading.Thread(target=go) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [201, 409]
    with clean_db.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM loans WHERE loan_number = '4100-0615'")) == 1


def test_n_cannot_be_activated_by_any_role(api: Api) -> None:
    iid = api.to_review("N")["id"]
    for user in ("u-ops-01", "u-rm-01", "u-col-01", "u-co-01", "u-aud-01"):
        assert api.as_(user).post(f"/intakes/{iid}/activate").status_code in (403, 409)


def test_decline_needs_reason_and_frees_package(api: Api, clean_db: Engine) -> None:
    iid = api.to_review("N")["id"]
    assert api.post(f"/intakes/{iid}/decline", json={"reason": ""}).status_code == 422
    r = api.post(f"/intakes/{iid}/decline", json={"reason": "Variable rate loans are out of scope"})
    assert r.status_code == 200 and r.json()["status"] == "DECLINED"
    row = next(p for p in api.get("/intake-queue").json() if p["key"] == "N")
    assert row["state"] == "WAITING"
    assert api.post(f"/intakes/{iid}/activate").status_code == 409
    with clean_db.connect() as conn:
        after = conn.scalar(
            text(
                "SELECT after FROM audit_events WHERE action = 'INTAKE_DECLINED' AND intake_id = :i"
            ),
            {"i": iid},
        )
    assert after["reason"] == "Variable rate loans are out of scope"
    assert api.post("/intake-queue/N/start").status_code == 201


def test_principal_and_rate_stored_exactly(api: Api, clean_db: Engine) -> None:
    iid = api.to_review("C")["id"]
    resolve_c(api, iid)
    api.post(f"/intakes/{iid}/activate")
    with clean_db.connect() as conn:
        principal, rate = conn.execute(text("SELECT principal, annual_rate FROM loans")).one()
    assert principal == Decimal("1250000.00") and rate == Decimal("6.500000")
