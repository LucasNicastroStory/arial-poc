#!/usr/bin/env python3
"""Generate the synthetic loan document PDFs (FR-007, FR-008, FR-009).

    python tools/generate_documents.py                    # write seed/pdf/<key>/<filename>
    python tools/generate_documents.py --out /tmp/pdfs    # write somewhere else
    python tools/generate_documents.py --only C           # one package

Inputs: seed/loans/<key>.json, seed/lender.json and seed/llm-recordings/<key>/<DOC_TYPE>.json.
Every field's recorded `source_text` is printed on its recorded `page`. After writing, every PDF is
read back with pdfplumber and the run fails if any source text, page count or footer is missing.

Run it through `make generate`, which uses the API image so fonts and libraries are identical on
every machine and the output is byte-for-byte repeatable.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pdfplumber
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = Path(__file__).resolve().parent / "templates"
FOOTER = "SYNTHETIC DATA. FOR DEMONSTRATION ONLY."

DOC_TYPES: dict[str, tuple[str, str]] = {
    # doc type: (template, title)
    "PROMISSORY_NOTE": ("promissory_note.html.j2", "Promissory Note"),
    "LOAN_AGREEMENT": ("loan_agreement.html.j2", "Loan Agreement"),
    "LOAN_APPLICATION": ("loan_application.html.j2", "Commercial Loan Application"),
    "GUARANTY": ("guaranty.html.j2", "Guaranty"),
    "SECURITY_AGREEMENT": ("security_agreement.html.j2", "Security Agreement"),
    "INSURANCE_CERTIFICATE": ("insurance_certificate.html.j2", "Certificate of Insurance"),
    "CLOSING_STATEMENT": ("closing_statement.html.j2", "Closing Statement"),
}


class GenerationError(RuntimeError):
    pass


def css_string(value: str) -> Markup:
    """Quote a value as a CSS string for the page header (safe inside a <style> element)."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("<", "\\3c ")
    # Not HTML-escaped on purpose: <style> content is raw text, and "<" is CSS-escaped above.
    return Markup(f'"{escaped}"')  # noqa: S704


def normalize(text: str) -> str:
    """Make PDF text comparable with a source text.

    A line wrap becomes a space, except after a hyphen inside a word ("cold-" + newline +
    "storage"), where the text simply continues. The templates never hyphenate words themselves.
    """
    text = re.sub(r"(?<=\S)-\n", "-", text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class FieldPrinter:
    """Template helper: prints one recorded field and checks it lands on its recorded page."""

    doc_type: str
    fields: dict[str, dict[str, Any]]
    forced_keys: set[str]
    used: set[str] = field(default_factory=set)

    def __call__(self, key: str, page: int, fine: bool = False) -> Markup:
        rec = self.fields.get(key)
        if rec is None:
            raise GenerationError(f"{self.doc_type}: template prints unknown field {key!r}")
        if rec["page"] != page:
            raise GenerationError(
                f"{self.doc_type}.{key}: template places it on page {page}, "
                f"recording says page {rec['page']}"
            )
        if key in self.forced_keys and not fine:
            raise GenerationError(
                f"{self.doc_type}.{key} has forced confidence; print it as fine print"
            )
        self.used.add(key)
        return Markup('<span class="fld">{}</span>').format(rec["source_text"])

    def forced(self, key: str) -> bool:
        return key in self.forced_keys

    def check_all_used(self) -> None:
        missing = sorted(set(self.fields) - self.used)
        if missing:
            raise GenerationError(f"{self.doc_type}: template never prints {missing}")


@dataclass(frozen=True)
class Job:
    key: str
    doc_type: str
    filename: str
    out_path: Path
    fields: list[dict[str, Any]]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def lender_context(seed: Path) -> dict[str, str]:
    lender = load_json(seed / "lender.json")
    # "Attn: Commercial Loan Servicing, 1 Demo Plaza, Phoenix, AZ 85004" -> street address only
    address = re.sub(r"^Attn:[^,]*,\s*", "", lender["notice"])
    return {"name": lender["name"], "address_line": address, "email": lender["email"]}


def render(env: Environment, seed: Path, key: str, out_dir: Path) -> list[Job]:
    loan = load_json(seed / "loans" / f"{key}.json")
    lender = lender_context(seed)
    note_date = loan["documents"]["PROMISSORY_NOTE"]["note_date"]  # fixed PDF metadata date
    forced_by_doc: dict[str, set[str]] = {}
    for dotted in loan.get("forcedConfidence", {}):
        doc_type, fkey = dotted.split(".", 1)
        forced_by_doc.setdefault(doc_type, set()).add(fkey)

    jobs: list[Job] = []
    for doc_type in loan["documents"]:
        if doc_type not in DOC_TYPES:
            raise GenerationError(f"{key}: no template for {doc_type}")
        rec_path = seed / "llm-recordings" / key / f"{doc_type}.json"
        if not rec_path.exists():
            raise GenerationError(f"{key}: no recording for {doc_type} at {rec_path}")
        rec = load_json(rec_path)
        fields = rec["ag02_extraction"]["fields"]
        template, title = DOC_TYPES[doc_type]
        printer = FieldPrinter(
            doc_type=f"{key}/{doc_type}",
            fields={f["key"]: f for f in fields},
            forced_keys=forced_by_doc.get(doc_type, set()),
        )
        html = env.get_template(template).render(
            doc={"title": title, "created": f"{note_date}T09:00:00Z"},
            loan=loan,
            lender=lender,
            f=printer,
            forced=printer.forced,
        )
        printer.check_all_used()
        out_path = out_dir / key / rec["file"]["filename"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        identifier = f"arial-{key}-{doc_type}".encode()
        # Embedded font subsets carry a timestamp; pin it so reruns are byte-identical.
        os.environ["SOURCE_DATE_EPOCH"] = str(
            int(dt.datetime.fromisoformat(f"{note_date}T09:00:00+00:00").timestamp())
        )
        HTML(string=html, base_url=str(TEMPLATES)).write_pdf(
            out_path, pdf_identifier=identifier, uncompressed_pdf=False
        )
        jobs.append(Job(key, doc_type, rec["file"]["filename"], out_path, fields))
    return jobs


def self_check(job: Job) -> list[str]:
    """Return a list of problems with one written PDF (FR-007, FR-008)."""
    problems: list[str] = []
    expected_pages = max(f["page"] for f in job.fields)
    with pdfplumber.open(job.out_path) as pdf:
        texts = [normalize(p.extract_text() or "") for p in pdf.pages]
    if len(texts) != expected_pages:
        problems.append(f"has {len(texts)} pages, recordings expect {expected_pages}")
    for n, text in enumerate(texts, start=1):
        if FOOTER not in text:
            problems.append(f"page {n} is missing the footer")
    for f in job.fields:
        page = f["page"]
        if page > len(texts) or normalize(f["source_text"]) not in texts[page - 1]:
            problems.append(
                f"{f['key']}: source text not found on page {page}: {f['source_text']!r}"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=Path, default=ROOT / "seed", help="seed folder")
    parser.add_argument(
        "--out", type=Path, default=None, help="output folder (default: <seed>/pdf)"
    )
    parser.add_argument("--only", action="append", default=[], help="package key, repeatable")
    args = parser.parse_args(argv)

    seed: Path = args.seed
    out_dir: Path = args.out or seed / "pdf"
    keys = args.only or sorted(p.stem for p in (seed / "loans").glob("*.json"))
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["j2", "html"]),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    env.filters["css_string"] = css_string

    jobs: list[Job] = []
    try:
        for key in keys:
            jobs.extend(render(env, seed, key, out_dir))
    except GenerationError as exc:
        print(f"generation failed: {exc}", file=sys.stderr)
        return 1

    failures = 0
    for job in jobs:
        for problem in self_check(job):
            failures += 1
            print(f"{job.key}/{job.filename}: {problem}", file=sys.stderr)
    print(f"source-text check: {len(jobs)} files, {failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
