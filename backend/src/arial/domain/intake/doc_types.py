"""Document types (02 section 10.1)."""

from __future__ import annotations

from enum import StrEnum


class DocType(StrEnum):
    PROMISSORY_NOTE = "PROMISSORY_NOTE"
    LOAN_AGREEMENT = "LOAN_AGREEMENT"
    LOAN_APPLICATION = "LOAN_APPLICATION"
    GUARANTY = "GUARANTY"
    SECURITY_AGREEMENT = "SECURITY_AGREEMENT"
    INSURANCE_CERTIFICATE = "INSURANCE_CERTIFICATE"
    CLOSING_STATEMENT = "CLOSING_STATEMENT"
    OTHER = "OTHER"


ALWAYS_REQUIRED: tuple[DocType, ...] = (
    DocType.PROMISSORY_NOTE,
    DocType.LOAN_AGREEMENT,
    DocType.LOAN_APPLICATION,
)

LABELS: dict[DocType, str] = {
    DocType.PROMISSORY_NOTE: "promissory note",
    DocType.LOAN_AGREEMENT: "loan agreement",
    DocType.LOAN_APPLICATION: "loan application",
    DocType.GUARANTY: "guaranty",
    DocType.SECURITY_AGREEMENT: "security agreement",
    DocType.INSURANCE_CERTIFICATE: "certificate of insurance",
    DocType.CLOSING_STATEMENT: "closing statement",
    DocType.OTHER: "other document",
}
