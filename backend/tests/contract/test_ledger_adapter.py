"""MockLedgerAdapter returns ledger rows that match the ledger contract (FR-110)."""

from __future__ import annotations

import json

import jsonschema
import pytest

from arial.adapters.ledger.mock import MockLedgerAdapter
from tests.fixtures_support import REPO, SEED

pytestmark = pytest.mark.contract

SCHEMA = json.loads(
    (REPO / "specs/001-repo-foundation/contracts/ledger.schema.json").read_text(encoding="utf-8")
)


def test_every_seed_ledger_reads_back() -> None:
    adapter = MockLedgerAdapter(SEED / "ledger")
    for path in sorted((SEED / "ledger").glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        jsonschema.validate(raw, SCHEMA)
        txns = adapter.get_transactions(path.stem)
        assert txns is not None and len(txns) == len(raw)
        assert all(t.loan_number == path.stem for t in txns)
        assert {t.type for t in txns} <= {"INSTALLMENT_PAYMENT", "LATE_CHARGE_PAYMENT"}


def test_unknown_loan_number_is_none() -> None:
    assert MockLedgerAdapter(SEED / "ledger").get_transactions("9999-0000") is None
