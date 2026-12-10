"""Idempotent seed loader (FR-006). F0 loads users; later features add their own seed steps."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from sqlalchemy import Engine
from sqlalchemy.dialects.postgresql import insert

from arial.adapters.db.models import User


def default_seed_dir() -> Path:
    """`ARIAL_SEED_DIR` in the container, otherwise `seed/` at the repository root."""
    configured = os.environ.get("ARIAL_SEED_DIR")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[4] / "seed"


def load_users(engine: Engine, seed_dir: Path) -> int:
    """Upsert every user in users.json by id. Running it twice changes nothing."""
    rows: list[dict[str, Any]] = json.loads((seed_dir / "users.json").read_text(encoding="utf-8"))
    records = [{k: row.get(k) for k in ("id", "name", "role", "email", "phone")} for row in rows]
    stmt = insert(User).values(records)
    stmt = stmt.on_conflict_do_update(
        index_elements=[User.id],
        set_={c: stmt.excluded[c] for c in ("name", "role", "email", "phone")},
    )
    with engine.begin() as conn:
        conn.execute(stmt)
    return len(records)
