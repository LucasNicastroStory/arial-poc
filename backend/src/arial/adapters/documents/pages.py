"""Page images (pypdfium2) and source-text location (pdfplumber). Research R3 and R6."""

from __future__ import annotations

import io
import re
from typing import Any

import pdfplumber
import pypdfium2 as pdfium

from arial.application.ports import Box, Highlight

RENDER_SCALE = 1.5
_SPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Same rule as tools/generate_documents.py: wraps become spaces, hyphen breaks join."""
    text = re.sub(r"(?<=\S)-\n", "-", text)
    return _SPACE.sub(" ", text).strip()


class PdfPages:
    def page_count(self, pdf: bytes) -> int:
        if not pdf.startswith(b"%PDF-"):
            raise ValueError("not a PDF")
        try:
            doc = pdfium.PdfDocument(pdf)
        except pdfium.PdfiumError as exc:
            raise ValueError("not a readable PDF") from exc
        try:
            return len(doc)
        finally:
            doc.close()

    def render_png(self, pdf: bytes, page: int) -> bytes:
        doc = pdfium.PdfDocument(pdf)
        try:
            if not 1 <= page <= len(doc):
                raise ValueError("page out of range")
            image = doc[page - 1].render(scale=RENDER_SCALE).to_pil()
            out = io.BytesIO()
            image.save(out, format="PNG", optimize=True)
            return out.getvalue()
        finally:
            doc.close()

    def locate(self, pdf: bytes, page: int, text: str) -> Highlight | None:
        return self.locate_many(pdf, [(page, text)])[0]

    def locate_many(self, pdf: bytes, items: list[tuple[int, str]]) -> list[Highlight | None]:
        results: list[Highlight | None] = []
        words_by_page: dict[int, list[dict[str, Any]]] = {}
        with pdfplumber.open(io.BytesIO(pdf)) as doc:
            for page, text in items:
                if not 1 <= page <= len(doc.pages):
                    results.append(None)
                    continue
                p = doc.pages[page - 1]
                if page not in words_by_page:
                    words_by_page[page] = p.extract_words(
                        keep_blank_chars=False, use_text_flow=True
                    )
                boxes = _find(words_by_page[page], normalize(text))
                results.append(
                    None
                    if boxes is None
                    else Highlight(
                        page=page, width=float(p.width), height=float(p.height), boxes=boxes
                    )
                )
        return results


def _find(words: list[dict[str, Any]], target: str) -> tuple[Box, ...] | None:
    """Find `target` in the page's word stream and return one box per line it spans."""
    if not target:
        return None
    stream = ""
    spans: list[tuple[int, int]] = []  # character span of each word in `stream`
    for i, w in enumerate(words):
        if i:
            prev = words[i - 1]
            new_line = abs(float(w["top"]) - float(prev["top"])) > 2
            hyphen_join = new_line and str(prev["text"]).endswith("-")
            if not hyphen_join:
                stream += " "
        start = len(stream)
        stream += str(w["text"])
        spans.append((start, len(stream)))
    at = stream.find(target)
    if at < 0:
        return None
    end = at + len(target)
    hit = [w for w, (s, e) in zip(words, spans, strict=True) if s < end and e > at]
    lines: dict[int, list[dict[str, Any]]] = {}
    for w in hit:
        lines.setdefault(round(float(w["top"])), []).append(w)
    return tuple(
        Box(
            x0=min(float(w["x0"]) for w in ws),
            top=min(float(w["top"]) for w in ws),
            x1=max(float(w["x1"]) for w in ws),
            bottom=max(float(w["bottom"]) for w in ws),
        )
        for _, ws in sorted(lines.items())
    )
