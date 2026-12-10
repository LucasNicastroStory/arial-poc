"""Data review by exception (US-03, FR-105 to FR-109, BR-102 to BR-104)."""

from __future__ import annotations

from typing import Any

import pytest
from sqlalchemy import Engine, text

from tests.integration.conftest import Api

pytestmark = pytest.mark.integration


def flag_by_code(api: Api, intake_id: str, code: str) -> tuple[dict[str, Any], dict[str, Any]]:
    return next((fd, fl) for fd, fl in api.open_flags(intake_id) if fl["code"] == code)


def test_loan_c_two_flags_first_with_highlights(api: Api) -> None:
    intake = api.to_review("C")
    fields = api.fields(intake["id"])
    first_two = fields[:2]
    assert {(f["key"], f["flags"][0]["code"]) for f in first_two} == {
        ("grace_days", "LOW_CONFIDENCE"),
        ("insured_name", "INSURED_NAME_MISMATCH"),
    }
    grace = next(f for f in first_two if f["key"] == "grace_days")
    assert grace["value"] == "10" and grace["confidence"] == 0.84 and grace["page"] == 2
    assert grace["highlight"]["page"] == 2 and grace["highlight"]["boxes"]
    assert all(not f["flags"] for f in fields[2:])
    assert all(f["highlight"] is not None for f in fields)  # every source text was found
    assert len(fields) == 21 + 14 + 15 + 8 + 3 + 10 + 4


def test_activation_blocked_until_both_flags_resolved(api: Api) -> None:
    intake = api.to_review("C")
    iid = intake["id"]
    assert api.post(f"/intakes/{iid}/activate").status_code == 409
    _, grace = flag_by_code(api, iid, "LOW_CONFIDENCE")
    assert api.resolve(iid, grace["id"], "CONFIRM").status_code == 200
    assert api.post(f"/intakes/{iid}/activate").status_code == 409
    _, insured = flag_by_code(api, iid, "INSURED_NAME_MISMATCH")
    no_reason = api.resolve(iid, insured["id"], "ACCEPT")
    assert no_reason.status_code == 422
    ok = api.resolve(iid, insured["id"], "ACCEPT", reason="Same entity, trade name variant")
    assert ok.status_code == 200
    assert api.intake(iid)["can_activate"] is True


def test_m_correction_clears_flag_and_keeps_original(api: Api, clean_db: Engine) -> None:
    iid = api.to_review("M")["id"]
    field, flag = flag_by_code(api, iid, "INSTALLMENT_MISMATCH")
    assert "16,458.23" in flag["message"] and "16,548.23" in flag["message"]
    r = api.resolve(iid, flag["id"], "CORRECT", value="16,548.23")
    assert r.status_code == 200
    corrected = next(f for f in r.json() if f["id"] == field["id"])
    assert (corrected["value"], corrected["original_value"], corrected["corrected"]) == (
        "16548.23",
        "16458.23",
        True,
    )
    assert api.open_flags(iid) == []
    with clean_db.connect() as conn:
        row = conn.execute(
            text(
                "SELECT before, after FROM audit_events "
                "WHERE action = 'FIELD_CORRECTED' AND intake_id = :i"
            ),
            {"i": iid},
        ).one()
    assert row.before["value"] == "16458.23" and row.after["value"] == "16548.23"


def test_wrong_correction_keeps_flag_open(api: Api) -> None:
    iid = api.to_review("M")["id"]
    _, flag = flag_by_code(api, iid, "INSTALLMENT_MISMATCH")
    api.resolve(iid, flag["id"], "CORRECT", value="16000.00")
    assert [fl["code"] for _, fl in api.open_flags(iid)] == ["INSTALLMENT_MISMATCH"]
    assert api.resolve(iid, flag["id"], "CORRECT", value="x").status_code == 409  # already resolved
    _, again = flag_by_code(api, iid, "INSTALLMENT_MISMATCH")
    assert api.resolve(iid, again["id"], "CORRECT", value="not money").status_code == 422


def test_o_agreement_amount_correction(api: Api) -> None:
    iid = api.to_review("O")["id"]
    field, flag = flag_by_code(api, iid, "AMOUNT_MISMATCH")
    assert field["doc_type"] == "LOAN_AGREEMENT" and field["key"] == "loan_amount"
    api.resolve(iid, flag["id"], "CORRECT", value="1150000.00")
    assert api.open_flags(iid) == []


def test_n_unsupported_cannot_be_accepted(api: Api) -> None:
    iid = api.to_review("N")["id"]
    flags = [fl for _, fl in api.open_flags(iid)]
    assert sorted(f["code"] for f in flags) == ["UNSUPPORTED", "UNSUPPORTED"]
    for f in flags:
        assert f["allowed_resolutions"] == ["CORRECT"]
        assert api.resolve(iid, f["id"], "CONFIRM").status_code == 422
        assert api.resolve(iid, f["id"], "ACCEPT", reason="Looks fine").status_code == 422
    assert api.post(f"/intakes/{iid}/activate").status_code == 409


@pytest.mark.parametrize("key", ["L", "P"])
def test_clean_packages_have_no_flags(api: Api, key: str) -> None:
    intake = api.to_review(key)
    assert intake["open_flags"] == 0 and intake["can_activate"] is True


def test_every_resolution_is_audited(api: Api, clean_db: Engine) -> None:
    iid = api.to_review("C")["id"]
    for _, flag in api.open_flags(iid):
        api.resolve(iid, flag["id"], "ACCEPT", reason="Checked against the source")
    with clean_db.connect() as conn:
        n = conn.scalar(
            text(
                "SELECT count(*) FROM audit_events "
                "WHERE action = 'FLAG_RESOLVED' AND intake_id = :i"
            ),
            {"i": iid},
        )
    assert n == 2
