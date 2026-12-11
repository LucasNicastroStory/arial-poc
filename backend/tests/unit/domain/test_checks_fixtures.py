"""Every recorded package raises exactly the expected flags (SC-002, 04 section 6)."""

from __future__ import annotations

import pytest

from arial.domain.intake.checks import run_checks
from arial.domain.intake.flags import FieldRef, FlagCode
from tests.fixtures_support import KEYS, recorded_docs

EXPECTED: dict[str, set[tuple[FlagCode, str, str]]] = {
    "C": {
        (FlagCode.LOW_CONFIDENCE, "PROMISSORY_NOTE", "grace_days"),
        (FlagCode.INSURED_NAME_MISMATCH, "INSURANCE_CERTIFICATE", "insured_name"),
    },
    "M": {(FlagCode.INSTALLMENT_MISMATCH, "PROMISSORY_NOTE", "stated_installment")},
    "N": {
        (FlagCode.UNSUPPORTED, "PROMISSORY_NOTE", "rate_type"),
        (FlagCode.UNSUPPORTED, "PROMISSORY_NOTE", "day_count"),
    },
    "O": {(FlagCode.AMOUNT_MISMATCH, "LOAN_AGREEMENT", "loan_amount")},
}


@pytest.mark.parametrize("key", KEYS)
def test_expected_flags(key: str) -> None:
    flags = run_checks(recorded_docs(key))
    got = set()
    for f in flags:
        assert isinstance(f.primary, FieldRef)
        got.add((f.code, f.primary.doc_id.split("/")[1], f.primary.key))
    assert got == EXPECTED.get(key, set())
    assert len(flags) == len(EXPECTED.get(key, set()))


def test_m_message_names_both_installments() -> None:
    (flag,) = run_checks(recorded_docs("M"))
    assert "16,458.23" in flag.message and "16,548.23" in flag.message


def test_c_without_guaranty_still_checks_cleanly() -> None:
    # The guaranty is held back; BR-101 handles it, the other checks are unchanged.
    flags = run_checks(recorded_docs("C", include_held_back=False))
    assert {f.code for f in flags} == {
        FlagCode.LOW_CONFIDENCE,
        FlagCode.INSURED_NAME_MISMATCH,
        FlagCode.GUARANTOR_MISMATCH,
    }
