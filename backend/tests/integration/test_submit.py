"""Submit, classify, completeness, late files, retry (US-02, FR-103, FR-104, FR-114, BR-101/102)."""

from __future__ import annotations

import pytest
from sqlalchemy import Engine

from tests.fixtures_support import SEED
from tests.integration.conftest import Api

pytestmark = pytest.mark.integration


def test_loan_c_is_incomplete_then_completes_with_late_guaranty(api: Api) -> None:
    started = api.start("C")
    assert started["late_files_available"] == []  # not before the first submission
    intake = api.submit(started["id"])
    assert intake["status"] == "INCOMPLETE"
    assert [m["reason"] for m in intake["completeness"]["missing"]] == [
        "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found."
    ]
    assert all(d["doc_type"] and d["doc_type_confidence"] >= 0.8 for d in intake["documents"])
    assert intake["late_files_available"] == [
        {"filename": "VerdeCanyon_Guaranty.pdf", "doc_hint": "GUARANTY"}
    ]
    r = api.post(f"/intakes/{intake['id']}/late-files")
    assert r.status_code == 201
    late = [d for d in r.json()["documents"] if d["late_arrival"]]
    assert [(d["filename"], d["state"]) for d in late] == [("VerdeCanyon_Guaranty.pdf", "PENDING")]
    intake = api.submit(intake["id"])
    assert intake["status"] == "DATA_REVIEW"
    assert intake["completeness"]["missing"] == []
    assert intake["open_flags"] == 2


def test_resubmit_classifies_only_new_files(api: Api, clean_db: Engine) -> None:
    intake = api.submit(api.start("C")["id"])
    api.post(f"/intakes/{intake['id']}/late-files")
    api.submit(intake["id"])
    with clean_db.connect() as conn:
        from sqlalchemy import text

        classified = conn.execute(
            text(
                "SELECT entity_id, count(*) FROM audit_events WHERE action = 'DOCUMENT_CLASSIFIED' "
                "AND intake_id = :i GROUP BY entity_id"
            ),
            {"i": intake["id"]},
        ).all()
    assert len(classified) == 7 and all(n == 1 for _, n in classified)


def test_submit_twice_without_new_files_is_refused(api: Api) -> None:
    intake = api.submit(api.start("C")["id"])
    assert api.post(f"/intakes/{intake['id']}/submit").status_code == 409


def test_low_classification_pauses_for_review(
    api: Api, clean_db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    from arial.agents import classifier as cl
    from arial.agents.schemas import Classification

    real = cl.classify

    def low(llm, pdf):  # type: ignore[no-untyped-def]
        out = real(llm, pdf)
        if out.value.doc_type == "SECURITY_AGREEMENT":
            value = Classification(
                doc_type="SECURITY_AGREEMENT", confidence=0.62, rationale="faint"
            )
            return type(out)(value, out.run, out.source)
        return out

    monkeypatch.setattr(cl, "classify", low)
    intake = api.submit(api.start("L")["id"])
    assert intake["status"] == "CLASSIFICATION_REVIEW"
    (flag,) = intake["document_flags"]
    assert flag["code"] == "LOW_CLASSIFICATION_CONFIDENCE" and flag["status"] == "OPEN"
    r = api.patch(
        f"/intakes/{intake['id']}/documents/{flag['document_id']}",
        json={"doc_type": "SECURITY_AGREEMENT"},
    )
    assert r.status_code == 200
    intake = api.intake(intake["id"])
    assert intake["status"] == "DATA_REVIEW"
    assert intake["document_flags"][0]["resolution"] == "CONFIRMED"


def test_duplicate_required_type_is_flagged(api: Api) -> None:
    intake_id = api.post("/intakes").json()["id"]
    for key, name in (
        ("L", "TontoBasinTimber_Promissory_Note.pdf"),
        ("P", "SaltRiverPrint_Promissory_Note.pdf"),
    ):
        data = (SEED / "pdf" / key / name).read_bytes()
        api.post(f"/intakes/{intake_id}/documents", files={"file": (name, data, "application/pdf")})
    intake = api.submit(intake_id)
    assert intake["status"] == "CLASSIFICATION_REVIEW"
    assert [f["code"] for f in intake["document_flags"]] == ["DUPLICATE_REQUIRED_TYPE"]


def test_unrecorded_file_fails_and_retry_reruns_only_it(api: Api, clean_db: Engine) -> None:
    from tests.integration.test_uploads import upload

    intake_id = api.post("/intakes").json()["id"]
    upload(
        api,
        intake_id,
        "unknown.pdf",
        (SEED / "pdf" / "A" / "Copperline_Promissory_Note.pdf").read_bytes() + b"\n%extra",
    )
    intake = api.submit(intake_id)
    (doc,) = intake["documents"]
    assert doc["state"] == "FAILED"
    assert doc["failure_reason"] == "No recorded output for this file in recorded mode"
    assert intake["status"] == "INCOMPLETE"  # no note, agreement or application could be read
    r = api.post(f"/intakes/{intake_id}/retry")
    assert r.status_code == 202
    assert api.intake(intake_id)["documents"][0]["state"] == "FAILED"


def test_seed_queue_files_match_recordings(api: Api) -> None:
    for key in "CLMNOP":
        intake = api.submit(api.start(key)["id"])
        assert all(d["state"] != "FAILED" for d in intake["documents"]), key
