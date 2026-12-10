"""Acting user, demo mode and the shared as-of date (FR-904, FR-905)."""

from __future__ import annotations

import pytest
from sqlalchemy import Engine, text

from arial.api.deps import settings_dep
from arial.config import Settings
from tests.integration.conftest import Api

pytestmark = pytest.mark.integration


def test_me(api: Api) -> None:
    me = api.get("/me").json()
    assert me["id"] == "u-ops-01" and me["role"] == "ops_analyst" and me["demo_mode"] is True
    assert "INTAKE_WRITE" in me["actions"]
    rm = api.as_("u-rm-01").get("/me").json()
    assert "INTAKE_WRITE" not in rm["actions"] and "LOAN_READ" in rm["actions"]


def test_as_of_is_shared_and_audited(api: Api, clean_db: Engine) -> None:
    assert api.client.get("/api/v1/system/as-of").json() == {"as_of": "2026-12-15"}
    r = api.as_("u-rm-01").put("/system/as-of", json={"as_of": "2027-01-12"})
    assert r.status_code == 200
    assert api.client.get("/api/v1/system/as-of").json() == {"as_of": "2027-01-12"}
    assert api.client.get("/api/v1/health").json()["as_of"] == "2027-01-12"
    with clean_db.connect() as conn:
        row = conn.execute(
            text("SELECT actor_id, before, after FROM audit_events WHERE action = 'AS_OF_CHANGED'")
        ).one()
    assert row.actor_id == "u-rm-01"
    assert (row.before["as_of"], row.after["as_of"]) == ("2026-12-15", "2027-01-12")


def test_demo_only_routes_without_demo_mode(api: Api) -> None:
    app = api.client.app
    app.dependency_overrides[settings_dep] = lambda: Settings(  # type: ignore[attr-defined]
        arial_env="dev", arial_demo_mode=False
    )
    try:
        assert api.put("/system/as-of", json={"as_of": "2027-01-12"}).status_code in (401, 404)
        assert api.get("/me").status_code == 401
    finally:
        app.dependency_overrides.pop(settings_dep)  # type: ignore[attr-defined]
