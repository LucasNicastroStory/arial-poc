"""Flag codes and values (research R7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class FlagCode(StrEnum):
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    SOURCE_NOT_FOUND = "SOURCE_NOT_FOUND"
    INVALID_VALUE = "INVALID_VALUE"
    BORROWER_NAME_MISMATCH = "BORROWER_NAME_MISMATCH"
    AMOUNT_MISMATCH = "AMOUNT_MISMATCH"
    INSTALLMENT_MISMATCH = "INSTALLMENT_MISMATCH"
    MATURITY_MISMATCH = "MATURITY_MISMATCH"
    GUARANTOR_MISMATCH = "GUARANTOR_MISMATCH"
    INSURED_NAME_MISMATCH = "INSURED_NAME_MISMATCH"
    TAX_ID_MISMATCH = "TAX_ID_MISMATCH"
    UNSUPPORTED = "UNSUPPORTED"
    LOW_CLASSIFICATION_CONFIDENCE = "LOW_CLASSIFICATION_CONFIDENCE"
    DUPLICATE_REQUIRED_TYPE = "DUPLICATE_REQUIRED_TYPE"


# Flags a person may confirm or accept. UNSUPPORTED can only be cleared by correcting the value.
ACCEPTABLE = frozenset(FlagCode) - {FlagCode.UNSUPPORTED}


@dataclass(frozen=True)
class FieldRef:
    """A field on one document: the document's identifier and the field key."""

    doc_id: str
    key: str


@dataclass(frozen=True)
class Flag:
    code: FlagCode
    rule: str
    message: str
    primary: FieldRef | None
    related: tuple[FieldRef, ...] = field(default=())
    doc_id: str | None = None  # document-level flags

    @property
    def fields(self) -> tuple[FieldRef, ...]:
        return ((self.primary,) if self.primary else ()) + self.related
