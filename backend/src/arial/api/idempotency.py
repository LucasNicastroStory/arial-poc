"""Idempotency-Key support for state-changing requests (03 section 9, research R10)."""

from __future__ import annotations

import datetime as dt
import hashlib
from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from arial.adapters.db.models import IdempotencyKey
from arial.application.errors import Conflict

RETENTION = dt.timedelta(hours=24)


class Idempotency:
    """Look up before doing the work; remember the response in the same transaction."""

    def __init__(
        self, session: Session, user_id: str, key: str | None, method: str, path: str, body: bytes
    ) -> None:
        self._session = session
        self._user_id = user_id
        self._key = key
        self._method = method
        self._path = path
        self._hash = hashlib.sha256(
            method.encode() + b" " + path.encode() + b"\n" + body
        ).hexdigest()

    def replay(self) -> JSONResponse | None:
        if not self._key:
            return None
        cutoff = dt.datetime.now(dt.UTC) - RETENTION
        row = self._session.scalar(
            select(IdempotencyKey).where(
                IdempotencyKey.user_id == self._user_id,
                IdempotencyKey.key == self._key,
                IdempotencyKey.created_at >= cutoff,
            )
        )
        if row is None:
            return None
        if row.request_hash != self._hash:
            raise Conflict("This Idempotency-Key was already used for a different request.")
        return JSONResponse(row.response_body, status_code=row.status_code)

    def respond(self, status_code: int, body: Any) -> JSONResponse:
        encoded = jsonable_encoder(body)
        if self._key:
            cutoff = dt.datetime.now(dt.UTC) - RETENTION
            self._session.execute(delete(IdempotencyKey).where(IdempotencyKey.created_at < cutoff))
            self._session.merge(
                IdempotencyKey(
                    user_id=self._user_id,
                    key=self._key,
                    method=self._method,
                    path=self._path,
                    request_hash=self._hash,
                    status_code=status_code,
                    response_body=encoded,
                    created_at=dt.datetime.now(dt.UTC),
                )
            )
        return JSONResponse(encoded, status_code=status_code)
