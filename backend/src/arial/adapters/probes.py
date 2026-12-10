"""Health probes for the components the shell page reports (FR-004)."""

from __future__ import annotations

import httpx
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError


def database_up(engine: Engine) -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True


class MailpitProbe:
    """Asks the local mail catcher's /readyz endpoint whether it is ready."""

    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None) -> None:
        self._url = base_url.rstrip("/") + "/readyz"
        self._transport = transport

    def up(self) -> bool:
        try:
            with httpx.Client(transport=self._transport, timeout=2.0, trust_env=False) as client:
                return client.get(self._url).status_code == 200
        except httpx.HTTPError:
            return False
