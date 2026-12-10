"""Seeding is idempotent (FR-006, US1 scenario 3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select, text
from sqlalchemy.exc import IntegrityError

from arial.adapters.db.models import User
from arial.seed.loader import load_users

pytestmark = pytest.mark.integration


def test_seeding_twice_leaves_exactly_five_users(db_engine: Engine, repo_root: Path) -> None:
    load_users(db_engine, repo_root / "seed")
    load_users(db_engine, repo_root / "seed")
    with db_engine.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(User)) == 5


def test_database_rejects_a_real_looking_email(db_engine: Engine) -> None:
    with pytest.raises(IntegrityError, match="users_email_synthetic"), db_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (id, name, role, email) "
                "VALUES ('u-x', 'X', 'rm', 'x@realbank.com')"
            )
        )


def test_database_rejects_an_unknown_role(db_engine: Engine) -> None:
    with pytest.raises(IntegrityError, match="users_role_allowed"), db_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (id, name, role, email) "
                "VALUES ('u-y', 'Y', 'admin', 'y@demobank.example')"
            )
        )
