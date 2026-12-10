"""BR-102 thresholds, BR-103 (a) to (g), BR-104 (FR-106). One pass and one fail per rule."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from arial.domain.intake.checks import (
    DocFields,
    FieldValue,
    classification_flag,
    duplicate_type_flags,
    run_checks,
)
from arial.domain.intake.doc_types import DocType
from arial.domain.intake.flags import FieldRef, FlagCode
from tests.fixtures_support import recorded_docs


def clean() -> list[DocFields]:
    return recorded_docs("A")  # Copperline: a clean package


def set_value(docs: list[DocFields], doc_type: DocType, key: str, value: str) -> list[DocFields]:
    out = []
    for d in docs:
        if d.doc_type == doc_type:
            fields = dict(d.fields)
            fields[key] = replace(fields[key], value=value)
            d = replace(d, fields=fields)
        out.append(d)
    return out


def codes(docs: list[DocFields]) -> list[str]:
    return [f.code for f in run_checks(docs)]


def test_clean_package_has_no_flags() -> None:
    assert run_checks(clean()) == []


@pytest.mark.parametrize(
    ("confidence", "flagged"), [("0.89", True), ("0.90", False), ("0.95", False)]
)
def test_field_threshold(confidence: str, flagged: bool) -> None:
    docs = clean()
    note = next(d for d in docs if d.doc_type == DocType.PROMISSORY_NOTE)
    fields = dict(note.fields)
    fields["grace_days"] = replace(fields["grace_days"], confidence=Decimal(confidence))
    docs = [replace(note, fields=fields) if d is note else d for d in docs]
    assert (FlagCode.LOW_CONFIDENCE in codes(docs)) is flagged


@pytest.mark.parametrize(("confidence", "flagged"), [("0.79", True), ("0.80", False)])
def test_classification_threshold(confidence: str, flagged: bool) -> None:
    assert (classification_flag("d1", "x.pdf", Decimal(confidence)) is not None) is flagged


def test_duplicate_required_type() -> None:
    flags = duplicate_type_flags(
        [("d1", DocType.PROMISSORY_NOTE, "a.pdf"), ("d2", DocType.PROMISSORY_NOTE, "b.pdf")]
    )
    assert [(f.code, f.doc_id) for f in flags] == [(FlagCode.DUPLICATE_REQUIRED_TYPE, "d2")]


def test_a_borrower_name() -> None:
    docs = set_value(
        clean(), DocType.LOAN_APPLICATION, "borrower_name", "Copperline Fabricators Inc."
    )
    flags = run_checks(docs)
    assert [f.code for f in flags] == [FlagCode.BORROWER_NAME_MISMATCH]
    assert flags[0].primary == FieldRef("A/LOAN_APPLICATION", "borrower_name")
    # suffix and case differences are fine
    assert (
        run_checks(
            set_value(
                clean(), DocType.LOAN_APPLICATION, "borrower_name", "COPPERLINE FABRICATION LLC"
            )
        )
        == []
    )


def test_b_amount() -> None:
    flags = run_checks(set_value(clean(), DocType.LOAN_AGREEMENT, "loan_amount", "6100000.00"))
    assert [f.code for f in flags] == [FlagCode.AMOUNT_MISMATCH]
    assert flags[0].primary == FieldRef("A/LOAN_AGREEMENT", "loan_amount")
    assert "6,100,000.00" in flags[0].message


@pytest.mark.parametrize(
    ("stated", "flagged"), [("119517.17", False), ("119517.18", True), ("119515.17", False)]
)
def test_c_installment_tolerance(stated: str, flagged: bool) -> None:
    docs = set_value(clean(), DocType.PROMISSORY_NOTE, "stated_installment", stated)
    assert (FlagCode.INSTALLMENT_MISMATCH in codes(docs)) is flagged


def test_d_maturity() -> None:
    flags = run_checks(set_value(clean(), DocType.PROMISSORY_NOTE, "maturity_date", "2030-03-01"))
    assert [f.code for f in flags] == [FlagCode.MATURITY_MISMATCH]
    assert "2030-02-01" in flags[0].message


def test_e_guarantor() -> None:
    docs = set_value(clean(), DocType.LOAN_AGREEMENT, "guarantors_named", "Jane Roe")
    assert codes(docs) == [FlagCode.GUARANTOR_MISMATCH]


def test_f_insured_name() -> None:
    docs = set_value(
        clean(), DocType.INSURANCE_CERTIFICATE, "insured_name", "Copperline Metals Inc."
    )
    flags = run_checks(docs)
    assert [f.code for f in flags] == [FlagCode.INSURED_NAME_MISMATCH]
    assert flags[0].rule == "BR-103(f)"


def test_g_tax_id() -> None:
    docs = clean()
    closing = next(d for d in docs if d.doc_type == DocType.CLOSING_STATEMENT)
    fields = dict(closing.fields)
    fields["tax_id"] = FieldValue("00-9999999", Decimal("0.99"), "Tax ID")
    docs = [replace(closing, fields=fields) if d is closing else d for d in docs]
    assert codes(docs) == [FlagCode.TAX_ID_MISMATCH]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("rate_type", "Variable (1-month SOFR + 2.75%)"),
        ("day_count", "Actual/360"),
        ("payment_frequency", "Quarterly"),
    ],
)
def test_unsupported_terms(key: str, value: str) -> None:
    flags = run_checks(set_value(clean(), DocType.PROMISSORY_NOTE, key, value))
    unsupported = [f for f in flags if f.code == FlagCode.UNSUPPORTED]
    assert len(unsupported) == 1
    assert unsupported[0].primary == FieldRef("A/PROMISSORY_NOTE", key)


def test_invalid_value() -> None:
    flags = run_checks(set_value(clean(), DocType.PROMISSORY_NOTE, "principal", "six million"))
    assert FlagCode.INVALID_VALUE in [f.code for f in flags]
