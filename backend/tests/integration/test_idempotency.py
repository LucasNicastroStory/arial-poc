"""Idempotency-Key behaviour (research R10, Constitution VIII)."""

from __future__ import annotations

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from arial.api.idempotency import Idempotency
from arial.application.errors import Conflict

pytestmark = pytest.mark.integration


def _idem(session: Session, user: str, key: str | None, body: bytes) -> Idempotency:
    return Idempotency(session, user, key, "POST", "/api/v1/intakes", body)


def test_same_key_same_request_replays(db_engine: Engine) -> None:
    with Session(db_engine) as s:
        first = _idem(s, "u-ops-01", "k-1", b"{}")
        assert first.replay() is None
        first.respond(201, {"id": "abc"})
        s.commit()
    with Session(db_engine) as s:
        replay = _idem(s, "u-ops-01", "k-1", b"{}").replay()
        assert replay is not None
        assert replay.status_code == 201
        assert replay.body == b'{"id":"abc"}'


def test_same_key_different_request_conflicts(db_engine: Engine) -> None:
    with Session(db_engine) as s:
        _idem(s, "u-ops-01", "k-2", b"{}").respond(201, {"id": "abc"})
        s.commit()
    with Session(db_engine) as s, pytest.raises(Conflict):
        _idem(s, "u-ops-01", "k-2", b'{"other": 1}').replay()


def test_keys_are_per_user_and_optional(db_engine: Engine) -> None:
    with Session(db_engine) as s:
        _idem(s, "u-ops-01", "k-3", b"{}").respond(201, {"id": "abc"})
        s.commit()
    with Session(db_engine) as s:
        assert _idem(s, "u-rm-01", "k-3", b"{}").replay() is None
        assert _idem(s, "u-ops-01", None, b"{}").replay() is None
