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


def ledger_txns(loan_number: str) -> list[Any] | None:
    """Seed ledger rows as domain transactions, or None when the ledger has no file."""
    import datetime as dt

    from arial.domain.servicing import Txn

    path = SEED / "ledger" / f"{loan_number}.json"
    if not path.is_file():
        return None
    rows = json.loads(path.read_text(encoding="utf-8"))
    return [
        Txn(
            id=r["id"],
            effective_date=dt.date.fromisoformat(r["effectiveDate"]),
            type=r["type"],
            amount=Decimal(r["amount"]),
            installment=int(r["installment"]),
        )
        for r in rows
    ]


def servicing_inputs(key: str) -> tuple[Any, Any, Any, list[Any]]:
    """(schedule, txns, ServicingTerms, CaseDates list) for one fixture loan."""
    import datetime as dt

    from arial.domain.schedule import schedule_for
    from arial.domain.servicing import ServicingTerms
    from arial.domain.stage import CaseDates
    from arial.domain.terms import note_terms_from_fields

    nt = note_terms_from_fields(note_values(key))
    funding = nt.note_date
    closing = SEED / "llm-recordings" / key / "CLOSING_STATEMENT.json"
    if closing.is_file():
        fields = {
            f["key"]: f["value"]
            for f in recording(key, "CLOSING_STATEMENT")["ag02_extraction"]["fields"]
        }
        funding = dt.date.fromisoformat(fields["funding_date"])
    terms = ServicingTerms(
        principal=nt.principal,
        annual_rate=nt.annual_rate,
        grace_days=nt.grace_days or 0,
        late_charge_pct=nt.late_charge_pct or Decimal(0),
        maturity_date=nt.maturity_date,
        funding_date=funding,
        default_rate_increment=nt.default_rate_increment,
        balloon=nt.installments < nt.amort_months,
    )
    cases_raw = json.loads((SEED / "default_cases.json").read_text(encoding="utf-8"))
    cases = []
    if key in cases_raw:
        c = cases_raw[key]
        cases.append(
            CaseDates(
                initiated=dt.date.fromisoformat(c["initiated"]),
                approved=dt.date.fromisoformat(c["approved"]) if c.get("approved") else None,
            )
        )
    return schedule_for(nt), ledger_txns(nt.loan_number), terms, cases


def expected_values() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(
        (FIXTURES / "expected_values_2026-12-15.json").read_text(encoding="utf-8")
    )
    return data
