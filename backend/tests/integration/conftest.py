"""API test client wired to the test database, a temporary document store and recorded agents."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from arial.adapters.documents.local import LocalDocumentStore
from arial.adapters.documents.pages import PdfPages
from arial.adapters.ledger.mock import MockLedgerAdapter
from arial.adapters.llm.recorded import RecordedLLM
from arial.adapters.queue.seed import SeedIntakeQueue
from arial.api.deps import container_dep, engine_dep
from arial.api.main import create_app
from arial.application.ports import OutboundEmail, SentReceipt
from arial.bootstrap import Container
from arial.seed.loader import load_users
from tests.fixtures_support import SEED

OPS, RM, COL, CO, AUD = "u-ops-01", "u-rm-01", "u-col-01", "u-co-01", "u-aud-01"
TABLES = (
    "outreach, communications, alerts, loan_briefs, default_cases, flags, extracted_fields, "
    "contacts, documents, loans, intakes, audit_events, idempotency_keys, system_settings"
)


@pytest.fixture(scope="session")
def recorded_llm() -> RecordedLLM:
    return RecordedLLM(SEED)


class FakeMailer:
    """Records what would have gone to the mail catcher."""

    def __init__(self) -> None:
        self.sent: list[tuple[OutboundEmail, str]] = []

    def send(self, message: OutboundEmail, idempotency_key: str) -> SentReceipt:
        self.sent.append((message, idempotency_key))
        return SentReceipt(message_id=f"<{idempotency_key}@test>")


@pytest.fixture
def mailer() -> FakeMailer:
    return FakeMailer()


@pytest.fixture
def container(tmp_path: Path, recorded_llm: RecordedLLM, mailer: FakeMailer) -> Container:
    return Container(
        seed_dir=SEED,
        documents=LocalDocumentStore(tmp_path / "documents"),
        pages=PdfPages(),
        queue=SeedIntakeQueue(SEED),
        ledger=MockLedgerAdapter(SEED / "ledger"),
        llm=recorded_llm,
        mailer=mailer,
    )


@pytest.fixture
def clean_db(db_engine: Engine) -> Engine:
    with db_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
    load_users(db_engine, SEED)
    return db_engine


class Api:
    """TestClient with a current demo user."""

    def __init__(self, client: TestClient) -> None:
        self.client = client
        self.user = OPS

    def as_(self, user: str) -> Api:
        other = Api(self.client)
        other.user = user
        return other

    def _headers(self, extra: dict[str, str] | None) -> dict[str, str]:
        return {"X-User-Id": self.user, **(extra or {})}

    def get(self, path: str, **kw: Any) -> Any:
        return self.client.get(
            f"/api/v1{path}", headers=self._headers(kw.pop("headers", None)), **kw
        )

    def post(self, path: str, **kw: Any) -> Any:
        return self.client.post(
            f"/api/v1{path}", headers=self._headers(kw.pop("headers", None)), **kw
        )

    def put(self, path: str, **kw: Any) -> Any:
        return self.client.put(
            f"/api/v1{path}", headers=self._headers(kw.pop("headers", None)), **kw
        )

    def patch(self, path: str, **kw: Any) -> Any:
        return self.client.patch(
            f"/api/v1{path}", headers=self._headers(kw.pop("headers", None)), **kw
        )

    # flows --------------------------------------------------------------------------------

    def start(self, key: str) -> dict[str, Any]:
        r = self.post(f"/intake-queue/{key}/start")
        assert r.status_code == 201, r.text
        body: dict[str, Any] = r.json()
        return body

    def submit(self, intake_id: str) -> dict[str, Any]:
        r = self.post(f"/intakes/{intake_id}/submit")
        assert r.status_code == 202, r.text
        return self.intake(intake_id)  # background processing has run in the test client

    def intake(self, intake_id: str) -> dict[str, Any]:
        r = self.get(f"/intakes/{intake_id}")
        assert r.status_code == 200, r.text
        body: dict[str, Any] = r.json()
        return body

    def fields(self, intake_id: str) -> list[dict[str, Any]]:
        r = self.get(f"/intakes/{intake_id}/fields")
        assert r.status_code == 200, r.text
        body: list[dict[str, Any]] = r.json()
        return body

    def open_flags(self, intake_id: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        return [
            (field, flag)
            for field in self.fields(intake_id)
            for flag in field["flags"]
            if flag["status"] == "OPEN"
        ]

    def to_review(self, key: str) -> dict[str, Any]:
        intake = self.submit(self.start(key)["id"])
        if intake["status"] == "INCOMPLETE" and intake["late_files_available"]:
            assert self.post(f"/intakes/{intake['id']}/late-files").status_code == 201
            intake = self.submit(intake["id"])
        assert intake["status"] == "DATA_REVIEW", intake
        return intake

    def resolve(self, intake_id: str, flag_id: str, action: str, **body: Any) -> Any:
        return self.post(
            f"/intakes/{intake_id}/flags/{flag_id}/resolve", json={"action": action, **body}
        )


@pytest.fixture
def api(clean_db: Engine, container: Container) -> Iterator[Api]:
    app = create_app()
    app.dependency_overrides[engine_dep] = lambda: clean_db
    app.dependency_overrides[container_dep] = lambda: container
    with TestClient(app) as client:
        yield Api(client)
