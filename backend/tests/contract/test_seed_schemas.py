"""Every seed file matches its contract schema in specs/001-repo-foundation/contracts/."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest

pytestmark = pytest.mark.contract

REPO = Path(__file__).resolve().parents[3]
CONTRACTS = REPO / "specs/001-repo-foundation/contracts"
SEED = REPO / "seed"

CASES = [
    ("seed-loan.schema.json", "loans/*.json", 16),
    ("ledger.schema.json", "ledger/*.json", None),
    ("recorded-output.schema.json", "llm-recordings/*/*.json", 94),
]


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize(("schema_name", "pattern", "expected"), CASES)
def test_seed_files_match_schema(schema_name: str, pattern: str, expected: int | None) -> None:
    schema = _load(CONTRACTS / schema_name)
    validator = jsonschema.Draft202012Validator(schema)
    files = sorted(SEED.glob(pattern))
    assert files, f"no files match seed/{pattern}"
    if expected is not None:
        assert len(files) == expected
    errors = [
        f"{f.relative_to(REPO)}: {e.message} at {list(e.absolute_path)}"
        for f in files
        for e in validator.iter_errors(_load(f))
    ]
    assert not errors, "\n".join(errors[:20])


def test_every_loan_document_has_a_recording() -> None:
    missing = [
        f"{loan.stem}/{doc_type}"
        for loan in sorted(SEED.glob("loans/*.json"))
        for doc_type in _load(loan)["documents"]
        if not (SEED / "llm-recordings" / loan.stem / f"{doc_type}.json").exists()
    ]
    assert not missing


def test_every_seed_ledger_belongs_to_a_seed_loan() -> None:
    numbers = {_load(p)["loanNumber"] for p in SEED.glob("loans/*.json")}
    assert {p.stem for p in SEED.glob("ledger/*.json")} <= numbers
