"""Seeded portfolio through the intake pipeline (US7, SC-007, 04 section 5)."""

from __future__ import annotations

import pytest
from sqlalchemy import Engine, text

from arial.bootstrap import Container
from arial.seed.portfolio import seed_portfolio
from tests.fixtures_support import SEEDED, expected_schedule
from tests.integration.conftest import Api

pytestmark = pytest.mark.integration


def test_seeding_activates_ten_loans_as_seed(
    api: Api, clean_db: Engine, container: Container
) -> None:
    result = seed_portfolio(clean_db, container)
    assert result.activated == list(SEEDED) and result.failed == []
    rows = api.get("/loans").json()["rows"]
    assert len(rows) == 10
    assert all(api.get(f"/loans/{x['id']}").json()["activated_by"] == "seed" for x in rows)
    with clean_db.connect() as conn:
        actors = set(
            conn.execute(text("SELECT DISTINCT actor_type, actor_id FROM audit_events")).all()
        )
    assert actors == {("SYSTEM", "seed"), ("AGENT", "AG-01"), ("AGENT", "AG-02")}
    queue = api.get("/intake-queue").json()
    assert len(queue) == 6 and all(p["state"] == "WAITING" for p in queue)


def test_seeded_schedules_match_fixtures(api: Api, clean_db: Engine, container: Container) -> None:
    seed_portfolio(clean_db, container)
    with clean_db.connect() as conn:
        keys: dict[object, str] = dict(
            conn.execute(
                text("SELECT l.id, i.queue_key FROM loans l JOIN intakes i ON i.id = l.intake_id")
            ).all()
        )
    for loan_id, key in keys.items():
        schedule = api.get(f"/loans/{loan_id}/schedule").json()["rows"]
        expected = expected_schedule(key)
        assert [(r["due_date"], r["payment"]) for r in schedule] == [
            (e["due_date"], e["payment"]) for e in expected
        ], key


def test_seeding_twice_changes_nothing(clean_db: Engine, container: Container) -> None:
    seed_portfolio(clean_db, container)
    with clean_db.connect() as conn:
        before = conn.scalar(text("SELECT count(*) FROM audit_events"))
    again = seed_portfolio(clean_db, container)
    assert again.activated == [] and again.skipped == list(SEEDED)
    with clean_db.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM loans")) == 10
        assert conn.scalar(text("SELECT count(*) FROM audit_events")) == before
