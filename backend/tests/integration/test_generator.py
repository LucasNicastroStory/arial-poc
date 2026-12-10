"""The document generator (FR-007, FR-008): 94 PDFs, footer on every page, every source text on its
recorded page, and the same text on every run. Also checks the committed PDFs are current."""

from __future__ import annotations

import filecmp
import importlib
import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.integration

REPO = Path(__file__).resolve().parents[3]
GENERATOR = REPO / "tools" / "generate_documents.py"

try:  # WeasyPrint needs Pango; CI installs it, and `make generate` runs in the API image.
    importlib.import_module("weasyprint")
    HAVE_WEASYPRINT = True
except OSError:
    HAVE_WEASYPRINT = False

needs_weasyprint = pytest.mark.skipif(
    not HAVE_WEASYPRINT, reason="WeasyPrint system libraries (Pango) are not installed"
)


def _generate(out: Path, *only: str) -> subprocess.CompletedProcess[str]:
    extra = [arg for key in only for arg in ("--only", key)]
    return subprocess.run(  # noqa: S603 - fixed arguments, our own script
        [sys.executable, str(GENERATOR), "--seed", str(REPO / "seed"), "--out", str(out), *extra],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture(scope="module")
def generated(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if not HAVE_WEASYPRINT:
        pytest.skip("WeasyPrint system libraries (Pango) are not installed")
    out = tmp_path_factory.mktemp("pdf")
    result = _generate(out)
    assert result.returncode == 0, result.stderr
    assert "source-text check: 94 files, 0 failures" in result.stdout
    return out


def _texts(pdf: Path) -> list[str]:
    import pdfplumber

    with pdfplumber.open(pdf) as doc:
        return [page.extract_text() or "" for page in doc.pages]


@needs_weasyprint
def test_generator_writes_94_files_with_footer_on_every_page(generated: Path) -> None:
    pdfs = sorted(generated.rglob("*.pdf"))
    assert len(pdfs) == 94
    for pdf in pdfs:
        for n, text in enumerate(_texts(pdf), start=1):
            assert "SYNTHETIC DATA. FOR DEMONSTRATION ONLY." in text, f"{pdf.name} page {n}"


@needs_weasyprint
def test_small_print_grace_clause_in_loan_c(generated: Path) -> None:
    import pdfplumber

    with pdfplumber.open(generated / "C" / "VerdeCanyon_Promissory_Note.pdf") as doc:
        words = doc.pages[1].extract_words(extra_attrs=["size"])
    texts = [w["text"] for w in words]
    target = ["within", "10", "days", "after", "its", "due"]
    start = next(i for i in range(len(texts)) if texts[i : i + len(target)] == target)
    clause = {round(w["size"], 1) for w in words[start : start + len(target)]}
    body = max(round(w["size"], 1) for w in words)
    assert max(clause) <= body - 2, f"grace clause sizes {clause}, body {body}"


@needs_weasyprint
def test_second_run_has_identical_text(generated: Path, tmp_path: Path) -> None:
    result = _generate(tmp_path, "C", "N")  # two packages keep the test quick
    assert result.returncode == 0, result.stderr
    for first in sorted(generated.glob("[CN]/*.pdf")):
        second = tmp_path / first.relative_to(generated)
        assert _texts(first) == _texts(second), first.name


@needs_weasyprint
def test_self_check_fails_when_a_source_text_is_missing(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location("generate_documents", GENERATOR)
    assert spec and spec.loader
    gen: Any = importlib.util.module_from_spec(spec)
    sys.modules["generate_documents"] = gen  # dataclasses look their module up here
    spec.loader.exec_module(gen)
    out = tmp_path / "C"
    out.mkdir()
    pdf = out / "x.pdf"
    from weasyprint import HTML

    HTML(string=f"<p>{gen.FOOTER}</p>").write_pdf(pdf)
    job = gen.Job(
        "C",
        "SECURITY_AGREEMENT",
        "x.pdf",
        pdf,
        [{"key": "ucc_filing", "page": 1, "source_text": "UCC financing statement filed as X"}],
    )
    problems = gen.self_check(job)
    assert any("ucc_filing" in p for p in problems)


def test_committed_pdfs_cover_every_recording() -> None:
    import json

    expected = {
        f"{rec.parent.name}/{json.loads(rec.read_text(encoding='utf-8'))['file']['filename']}"
        for rec in (REPO / "seed" / "llm-recordings").glob("*/*.json")
    }
    committed = {f"{p.parent.name}/{p.name}" for p in (REPO / "seed" / "pdf").glob("*/*.pdf")}
    assert committed == expected


@needs_weasyprint
def test_committed_pdfs_have_the_generated_text(generated: Path) -> None:
    # Font versions can differ between the API image and this machine, which can move line
    # breaks, so compare the words on each page rather than the bytes or the raw lines.
    def words(pdf: Path) -> list[list[str]]:
        return [text.replace("-\n", "-").split() for text in _texts(pdf)]

    for committed in sorted((REPO / "seed" / "pdf").rglob("*.pdf")):
        fresh = generated / committed.relative_to(REPO / "seed" / "pdf")
        if filecmp.cmp(committed, fresh, shallow=False):
            continue
        assert words(committed) == words(fresh), f"{committed.name} is stale: run make generate"
