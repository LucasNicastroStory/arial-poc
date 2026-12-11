"""Page rendering and source-text location (FR-107, research R3 and R6)."""

from __future__ import annotations

import pytest

from arial.adapters.documents.pages import PdfPages
from tests.fixtures_support import SEED, recording

NOTE_C = SEED / "pdf" / "C" / "VerdeCanyon_Promissory_Note.pdf"


@pytest.fixture(scope="module")
def pages() -> PdfPages:
    return PdfPages()


def test_page_count_and_render(pages: PdfPages) -> None:
    pdf = NOTE_C.read_bytes()
    assert pages.page_count(pdf) == 3
    png = pages.render_png(pdf, 2)
    assert png.startswith(b"\x89PNG")


def test_not_a_pdf(pages: PdfPages) -> None:
    with pytest.raises(ValueError):
        pages.page_count(b"hello, this is text")
    with pytest.raises(ValueError):
        pages.page_count(b"%PDF-1.7 broken")


def test_every_note_field_is_located(pages: PdfPages) -> None:
    pdf = NOTE_C.read_bytes()
    for f in recording("C", "PROMISSORY_NOTE")["ag02_extraction"]["fields"]:
        hit = pages.locate(pdf, f["page"], f["source_text"])
        assert hit is not None, f["key"]
        assert hit.boxes and all(b.x1 > b.x0 and b.bottom > b.top for b in hit.boxes)
        assert hit.width > 0 and hit.height > 0


def test_small_print_grace_clause_is_located(pages: PdfPages) -> None:
    hit = pages.locate(
        NOTE_C.read_bytes(),
        2,
        "if any installment is not received within 10 days after its due date",
    )
    assert hit is not None
    assert all(b.bottom - b.top < 9 for b in hit.boxes)  # small print


def test_hyphen_break_is_located(pages: PdfPages) -> None:
    pdf = (SEED / "pdf" / "M" / "SuperstitionBrewing_Security_Agreement.pdf").read_bytes()
    text = (
        "Debtor grants Secured Party a security interest in all brewhouse, canning and "
        "cold-storage equipment and inventory."
    )
    hit = pages.locate(pdf, 1, text)
    assert hit is not None and len(hit.boxes) >= 2


def test_absent_text_and_wrong_page(pages: PdfPages) -> None:
    pdf = NOTE_C.read_bytes()
    assert pages.locate(pdf, 1, "This text is not in the note") is None
    assert pages.locate(pdf, 1, "commencing on April 1, 2022") is None  # it is on page 2
    assert pages.locate(pdf, 9, "anything") is None
