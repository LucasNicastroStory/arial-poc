"""Ports: the only way application code reaches the outside world (Constitution VIII)."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Protocol


class Clock(Protocol):
    """Supplies the as-of date. Domain code never reads the system clock (Constitution III)."""

    def today(self) -> dt.date:
        """Return the as-of date."""


@dataclass(frozen=True)
class OutboundEmail:
    to_name: str
    to_address: str
    from_name: str
    from_address: str
    subject: str
    body: str


@dataclass(frozen=True)
class SentReceipt:
    message_id: str


class Mailer(Protocol):
    """Sends email. Demo and dev adapters only reach the local mail catcher."""

    def send(self, message: OutboundEmail, idempotency_key: str) -> SentReceipt:
        """Send once per idempotency key and return the message ID."""
