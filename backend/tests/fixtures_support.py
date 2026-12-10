"""Helpers that read the spec pack fixtures and recordings for tests."""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from arial.domain.intake.checks import DocFields, FieldValue
from arial.domain.intake.doc_types import DocType

REPO = Path(__file__).resolve().parents[2]
SEED = REPO / "seed"
FIXTURES = REPO / "docs" / "spec-inputs" / "fixtures"
KEYS = tuple("ABCDEFGHIJKLMNOP")
SEEDED = tuple("ABDEFGHIJK")
QUEUE = tuple("CLMNOP")


def recording(key: str, doc_type: str) -> dict[str, Any]:
    path = SEED / "llm-recordings" / key / f"{doc_type}.json"
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def recorded_docs(key: str, *, include_held_back: bool = True) -> list[DocFields]:
    loan = json.loads((SEED / "loans" / f"{key}.json").read_text(encoding="utf-8"))
    docs = []
    for doc_type in loan["documents"]:
        if not include_held_back and doc_type in loan["heldBackDocuments"]:
            continue
        rec = recording(key, doc_type)
        fields = {
            f["key"]: FieldValue(
                value=f["value"],
                confidence=Decimal(str(f["confidence"])),
                label=f["label"],
                value_type=f["type"],
            )
            for f in rec["ag02_extraction"]["fields"]
        }
        docs.append(
            DocFields(doc_id=f"{key}/{doc_type}", doc_type=DocType(doc_type), fields=fields)
        )
    return docs


def note_values(key: str) -> dict[str, str]:
    rec = recording(key, "PROMISSORY_NOTE")
    return {f["key"]: f["value"] for f in rec["ag02_extraction"]["fields"]}


def expected_schedule(key: str) -> list[dict[str, str]]:
    path = FIXTURES / f"expected_schedule_loan_{key}.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))
