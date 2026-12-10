"""Health, as-of and users endpoints against contracts/api-f0.openapi.yaml (FR-004, FR-005)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine

from arial.adapters.probes import MailpitProbe
from arial.api.deps import engine_dep, mail_probe_dep
from arial.api.main import create_app
from arial.seed.loader import load_users

pytestmark = pytest.mark.integration

CONTRACT = (
    Path(__file__).resolve().parents[3] / "specs/001-repo-foundation/contracts/api-f0.openapi.yaml"
)


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    return loaded


def validate(spec: dict[str, Any], schema: dict[str, Any], body: Any) -> None:
    wrapped = {**schema, "components": spec["components"]}
    jsonschema.validate(body, wrapped, cls=jsonschema.Draft202012Validator)


def response_schema(spec: dict[str, Any], path: str) -> dict[str, Any]:
    op = spec["paths"][path]["get"]
    schema: dict[str, Any] = op["responses"]["200"]["content"]["application/json"]["schema"]
    return schema


def mail(up: bool) -> MailpitProbe:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/readyz"
        return httpx.Response(200 if up else 503)

    return MailpitProbe("http://mailpit:8025", transport=httpx.MockTransport(handler))


@pytest.fixture
def client_for(db_engine: Engine) -> Iterator[Any]:
    app = create_app()

    def build(*, db: Engine, mail_up: bool) -> TestClient:
        app.dependency_overrides[engine_dep] = lambda: db
        app.dependency_overrides[mail_probe_dep] = lambda: mail(mail_up)
        return TestClient(app)

    yield build
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def dead_db() -> Engine:
    # Nothing listens on port 1, so the connection is refused at once.
    return create_engine(
        "postgresql+psycopg://x:y@127.0.0.1:1/none", connect_args={"connect_timeout": 1}
    )


@pytest.mark.parametrize(
    ("db_up", "mail_up", "status"),
    [
        (True, True, "ok"),
        (False, True, "degraded"),
        (True, False, "degraded"),
        (False, False, "degraded"),
    ],
)
def test_health_reports_each_component(
    spec: dict[str, Any],
    client_for: Any,
    db_engine: Engine,
    dead_db: Engine,
    db_up: bool,
    mail_up: bool,
    status: str,
) -> None:
    client = client_for(db=db_engine if db_up else dead_db, mail_up=mail_up)
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    validate(spec, response_schema(spec, "/health"), body)
    assert body["status"] == status
    assert body["components"] == {
        "database": "up" if db_up else "down",
        "mail": "up" if mail_up else "down",
    }
    assert body["as_of"] == "2026-12-15"


def test_real_mail_probe_reports_down_when_nothing_listens() -> None:
    assert MailpitProbe("http://127.0.0.1:1").up() is False


def test_as_of_matches_contract(spec: dict[str, Any], client_for: Any, db_engine: Engine) -> None:
    res = client_for(db=db_engine, mail_up=True).get("/api/v1/system/as-of")
    assert res.status_code == 200
    validate(spec, response_schema(spec, "/system/as-of"), res.json())
    assert res.json() == {"as_of": "2026-12-15"}


def test_users_lists_the_five_seed_users(
    spec: dict[str, Any], client_for: Any, db_engine: Engine, repo_root: Path
) -> None:
    load_users(db_engine, repo_root / "seed")
    res = client_for(db=db_engine, mail_up=True).get("/api/v1/users")
    assert res.status_code == 200
    body = res.json()
    validate(spec, response_schema(spec, "/users"), body)
    assert [u["id"] for u in body] == sorted(u["id"] for u in body)
    assert len(body) == 5
    assert {u["role"] for u in body} == {
        "ops_analyst",
        "rm",
        "collections",
        "credit_officer",
        "auditor",
    }
