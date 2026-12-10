"""Intake queue (US-21, FR-113)."""

from __future__ import annotations

import pytest

from tests.integration.conftest import Api

pytestmark = pytest.mark.integration


def test_queue_lists_six_packages_newest_first(api: Api) -> None:
    r = api.get("/intake-queue")
    assert r.status_code == 200
    rows = r.json()
    assert [p["borrower"] for p in rows] == [
        "Verde Canyon Foods Co.",
        "Tonto Basin Timber Co.",
        "Superstition Brewing Company",
        "Pinal Agritech LLC",
        "Cave Creek Fitness Clubs Inc.",
        "Salt River Print Works Inc.",
    ]
    c = rows[0]
    assert c["loan_number"] == "4100-0117"
    assert c["principal"] == "1250000.00"
    assert c["pdf_count"] == 6
    assert c["received"] == "2026-12-14"
    assert c["source"] == "Closing team (Tempe)"
    assert c["note"] == "Guaranty to follow from borrower counsel"
    assert all(p["state"] == "WAITING" for p in rows)


def test_queue_reveals_no_problems(api: Api) -> None:
    text = api.get("/intake-queue").text.lower()
    for hint in ("flag", "mismatch", "unsupported", "confidence", "variable"):
        assert hint not in text


def test_start_creates_intake_with_all_files(api: Api) -> None:
    intake = api.start("L")
    assert intake["status"] == "UPLOADED"
    assert intake["queue_key"] == "L"
    assert len(intake["documents"]) == 5
    assert all(d["state"] == "PENDING" for d in intake["documents"])
    row = next(p for p in api.get("/intake-queue").json() if p["key"] == "L")
    assert row["state"] == "IN_PROGRESS" and row["intake_id"] == intake["id"]


def test_started_package_cannot_start_again(api: Api) -> None:
    api.start("L")
    r = api.post("/intake-queue/L/start")
    assert r.status_code == 409
    assert r.headers["content-type"].startswith("application/problem+json")
    assert "already in progress" in r.json()["detail"]


def test_seeded_and_unknown_packages_cannot_start(api: Api) -> None:
    assert api.post("/intake-queue/A/start").status_code == 404
    assert api.post("/intake-queue/Z/start").status_code == 404


def test_activated_package_links_to_loan(api: Api) -> None:
    intake = api.to_review("L")
    loan = api.post(f"/intakes/{intake['id']}/activate").json()
    row = next(p for p in api.get("/intake-queue").json() if p["key"] == "L")
    assert row["state"] == "ACTIVATED" and row["loan_id"] == loan["id"]
    assert api.post("/intake-queue/L/start").status_code == 409
