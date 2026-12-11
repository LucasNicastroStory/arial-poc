"""Builds the adapters for the running service (used by the API and by seeding)."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from arial.adapters.documents.local import LocalDocumentStore
from arial.adapters.documents.notice import WeasyNoticeRenderer
from arial.adapters.documents.pages import PdfPages
from arial.adapters.ledger.mock import MockLedgerAdapter
from arial.adapters.llm.template import TemplateWriter
from arial.adapters.mailer.smtp import SmtpMailer
from arial.adapters.queue.seed import SeedIntakeQueue
from arial.application.ports import (
    LLM,
    DocumentStore,
    IntakeQueue,
    Mailer,
    NoticeRenderer,
    PageRenderer,
    ServicingLedger,
    Writer,
)
from arial.config import Settings, get_settings
from arial.seed.paths import default_seed_dir


@dataclass(frozen=True)
class Container:
    """Adapters for the running service. Tests build their own."""

    seed_dir: Path
    documents: DocumentStore
    pages: PageRenderer
    queue: IntakeQueue
    ledger: ServicingLedger
    llm: LLM
    writer: Writer = field(default_factory=TemplateWriter)
    mailer: Mailer | None = None
    notices: NoticeRenderer = field(default_factory=WeasyNoticeRenderer)


def build_llm(settings: Settings, seed_dir: Path) -> LLM:
    if settings.arial_llm_mode == "live":
        from arial.adapters.llm.gemini import GeminiLLM

        return GeminiLLM(settings.arial_model)
    from arial.adapters.llm.recorded import RecordedLLM

    return RecordedLLM(seed_dir)


def build_writer(settings: Settings, llm: LLM) -> Writer:
    """AG-03/AG-04: the model in live mode, the deterministic template otherwise (research R4)."""
    from arial.adapters.llm.gemini import GeminiLLM

    if settings.arial_llm_mode == "live" and isinstance(llm, GeminiLLM):
        from arial.agents.writer import GeminiWriter

        return GeminiWriter(llm)
    return TemplateWriter()


def build_container(settings: Settings, *, recorded: bool = False) -> Container:
    seed_dir = Path(settings.arial_seed_dir) if settings.arial_seed_dir else default_seed_dir()
    from arial.adapters.llm.recorded import RecordedLLM

    llm = RecordedLLM(seed_dir) if recorded else build_llm(settings, seed_dir)
    return Container(
        seed_dir=seed_dir,
        documents=LocalDocumentStore(Path(settings.arial_document_dir)),
        pages=PdfPages(),
        queue=SeedIntakeQueue(seed_dir),
        ledger=MockLedgerAdapter(seed_dir / "ledger"),
        llm=llm,
        writer=TemplateWriter() if recorded else build_writer(settings, llm),
        mailer=SmtpMailer(settings),
    )


@lru_cache(maxsize=1)
def container() -> Container:
    return build_container(get_settings())
