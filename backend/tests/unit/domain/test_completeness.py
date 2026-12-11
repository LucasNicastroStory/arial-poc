"""BR-101 completeness (FR-104)."""

from __future__ import annotations

from arial.domain.intake.completeness import completeness
from arial.domain.intake.doc_types import DocType as T

BASE = [T.PROMISSORY_NOTE, T.LOAN_AGREEMENT, T.LOAN_APPLICATION]


def test_complete_without_guarantors() -> None:
    report = completeness([*BASE, T.INSURANCE_CERTIFICATE], guarantors_named=[])
    assert report.complete


def test_each_required_type_is_named_when_missing() -> None:
    report = completeness([T.LOAN_AGREEMENT, T.OTHER])
    assert not report.complete
    assert [m.doc_type for m in report.missing] == [T.PROMISSORY_NOTE, T.LOAN_APPLICATION]
    assert report.missing[0].reason == "No promissory note found."


def test_other_documents_do_not_count() -> None:
    assert completeness([T.OTHER, T.OTHER]).missing[0].doc_type == T.PROMISSORY_NOTE
    assert T.OTHER not in completeness([*BASE, T.OTHER]).found


def test_guaranty_rule_waits_for_extraction() -> None:
    assert completeness(BASE, guarantors_named=None).complete


def test_missing_guaranty_message_for_loan_c() -> None:
    report = completeness(
        BASE, guarantors_named=["Okafor Family Holdings LLC"], guarantors_found=[]
    )
    assert not report.complete
    assert report.missing[0].doc_type == T.GUARANTY
    assert report.missing[0].reason == (
        "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found."
    )


def test_guaranty_matches_ignoring_suffix_and_case() -> None:
    report = completeness(
        [*BASE, T.GUARANTY],
        guarantors_named=["Okafor Family Holdings LLC"],
        guarantors_found=["okafor family holdings"],
    )
    assert report.complete


def test_one_guaranty_per_named_guarantor() -> None:
    report = completeness(
        [*BASE, T.GUARANTY],
        guarantors_named=["A Person", "B Holdings LLC"],
        guarantors_found=["A Person"],
    )
    assert [m.reason for m in report.missing] == [
        "Loan agreement names B Holdings LLC as guarantor. No guaranty found."
    ]
