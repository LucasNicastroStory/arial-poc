"""Ports: the only way application code reaches the outside world (Constitution VIII)."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Any, Protocol

from arial.domain.brief import BriefPoint, Facts
from arial.domain.default import Notice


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


# --- F1 ports ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class LLMResponse:
    """A model's JSON answer and where it came from (Constitution IV)."""

    payload: dict[str, Any]
    model_id: str
    model_version: str
    source: str  # recording path, or "live"


class NoRecording(LookupError):
    """Recorded mode has no stored output for this input."""


class LLM(Protocol):
    """One structured call on one PDF. Agents build the prompt and validate the answer."""

    def generate(
        self, *, prompt_version: str, prompt: str, pdf: bytes, response_schema: dict[str, Any]
    ) -> LLMResponse:
        """Return the model's JSON answer for this PDF and prompt."""


@dataclass(frozen=True)
class StoredFile:
    sha256: str
    key: str
    size: int


class DocumentStore(Protocol):
    def put(self, data: bytes) -> StoredFile:
        """Store bytes by content; storing the same bytes twice returns the same key."""

    def get(self, key: str) -> bytes:
        """Return stored bytes."""

    def cache_get(self, key: str, name: str) -> bytes | None:
        """Return a derived artefact (such as a page image) if cached."""

    def cache_put(self, key: str, name: str, data: bytes) -> None:
        """Cache a derived artefact next to the stored file."""


@dataclass(frozen=True)
class Box:
    x0: float
    top: float
    x1: float
    bottom: float


@dataclass(frozen=True)
class Highlight:
    page: int
    width: float
    height: float
    boxes: tuple[Box, ...]


class PageRenderer(Protocol):
    def page_count(self, pdf: bytes) -> int:
        """Number of pages; raises ValueError if the bytes are not a readable PDF."""

    def render_png(self, pdf: bytes, page: int) -> bytes:
        """One page as a PNG image."""

    def locate(self, pdf: bytes, page: int, text: str) -> Highlight | None:
        """Where `text` appears on `page`, or None if it does not."""

    def locate_many(self, pdf: bytes, items: list[tuple[int, str]]) -> list[Highlight | None]:
        """`locate` for many (page, text) pairs, opening the PDF once."""


@dataclass(frozen=True)
class PackageFile:
    filename: str
    doc_type_hint: str


@dataclass(frozen=True)
class QueuePackage:
    key: str
    borrower: str
    loan_number: str
    principal: str
    received: dt.date | None
    source: str | None
    note: str | None
    files: tuple[PackageFile, ...]
    held_back: tuple[PackageFile, ...]
    in_queue: bool


class IntakeQueue(Protocol):
    def packages(self) -> list[QueuePackage]:
        """Packages waiting for intake, newest first."""

    def package(self, key: str) -> QueuePackage | None:
        """Any package by key, including seeded ones."""

    def read(self, key: str, filename: str) -> bytes:
        """The bytes of one package file."""


@dataclass(frozen=True)
class LedgerTxn:
    transaction_id: str
    loan_number: str
    effective_date: dt.date
    type: str
    amount: str
    installment_number: int


class ServicingLedger(Protocol):
    def get_transactions(self, loan_number: str) -> list[LedgerTxn] | None:
        """Read-only. None when the ledger has no record of the loan number."""


@dataclass(frozen=True)
class WrittenBrief:
    points: list[BriefPoint]
    model_id: str
    model_version: str
    prompt_version: str


@dataclass(frozen=True)
class WrittenOutreach:
    subject: str
    body: str
    model_id: str
    model_version: str
    prompt_version: str


class Writer(Protocol):
    """Writes text from a facts payload only (AG-03 brief; AG-04 outreach in F3)."""

    def brief(self, facts: Facts) -> WrittenBrief:
        """Write 5 to 8 points, each naming the fact keys it relies on."""

    def outreach(self, facts: Facts, rule: str | None) -> WrittenOutreach:
        """Draft an email for an alert rule (or a general one) from the facts only."""


class NoticeRenderer(Protocol):
    """Renders the notice of default (BR-404)."""

    def pdf(self, n: Notice) -> bytes:
        """Return the notice as PDF bytes."""
