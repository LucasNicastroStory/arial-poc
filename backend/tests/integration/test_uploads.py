"""Uploads (US-01, FR-101, FR-102)."""

from __future__ import annotations

from typing import Any

import pytest

from tests.fixtures_support import SEED
from tests.integration.conftest import Api

pytestmark = pytest.mark.integration

PDF = (SEED / "pdf" / "A" / "Copperline_Promissory_Note.pdf").read_bytes()


def upload(api: Api, intake_id: str, name: str, data: bytes) -> Any:
    return api.post(
        f"/intakes/{intake_id}/documents", files={"file": (name, data, "application/pdf")}
    )


def test_create_and_upload(api: Api) -> None:
    intake = api.post("/intakes").json()
    assert intake["status"] == "UPLOADED"
    r = upload(api, intake["id"], "note.pdf", PDF)
    assert r.status_code == 201
    assert r.json()["page_count"] == 3
    assert [d["filename"] for d in api.intake(intake["id"])["documents"]] == ["note.pdf"]


def test_rejections_keep_other_files(api: Api) -> None:
    intake_id = api.post("/intakes").json()["id"]
    assert upload(api, intake_id, "note.pdf", PDF).status_code == 201
    not_pdf = upload(api, intake_id, "notes.pdf", b"plain text pretending to be a pdf")
    assert not_pdf.status_code == 422 and "not a PDF" in not_pdf.json()["detail"]
    big = upload(api, intake_id, "big.pdf", b"%PDF-1.7\n" + b"0" * (25 * 1024 * 1024))
    assert big.status_code == 422 and "over 25 MB" in big.json()["detail"]
    dup = upload(api, intake_id, "copy.pdf", PDF)
    assert dup.status_code == 422 and "duplicate of note.pdf" in dup.json()["detail"]
    assert [d["filename"] for d in api.intake(intake_id)["documents"]] == ["note.pdf"]


def test_twenty_file_limit(api: Api) -> None:
    intake_id = api.post("/intakes").json()["id"]
    pdfs = sorted((SEED / "pdf").glob("*/*.pdf"))[:21]
    for p in pdfs[:20]:
        assert upload(api, intake_id, p.name, p.read_bytes()).status_code == 201
    r = upload(api, intake_id, pdfs[20].name, pdfs[20].read_bytes())
    assert r.status_code == 422 and "at most 20" in r.json()["detail"]


def test_same_file_in_two_intakes_is_allowed(api: Api) -> None:
    for _ in range(2):
        intake_id = api.post("/intakes").json()["id"]
        assert upload(api, intake_id, "note.pdf", PDF).status_code == 201


def test_idempotent_create(api: Api) -> None:
    first = api.post("/intakes", headers={"Idempotency-Key": "abc"})
    again = api.post("/intakes", headers={"Idempotency-Key": "abc"})
    assert first.status_code == again.status_code == 201
    assert first.json()["id"] == again.json()["id"]
