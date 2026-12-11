"""BR-102 thresholds, BR-103 consistency and BR-104 support checks. Pure."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from arial.domain.dates import parse_date
from arial.domain.intake.doc_types import ALWAYS_REQUIRED, LABELS, DocType
from arial.domain.intake.flags import FieldRef, Flag, FlagCode
from arial.domain.intake.names import parse_guarantors, same_name
from arial.domain.money import money_display, parse_money, parse_pct
from arial.domain.schedule import level_payment, schedule_for
from arial.domain.terms import NoteTerms, note_terms_from_fields, parse_bool, parse_int

FIELD_THRESHOLD = Decimal("0.90")  # BR-102
CLASSIFICATION_THRESHOLD = Decimal("0.80")  # BR-102
INSTALLMENT_TOLERANCE = Decimal("1.00")  # BR-103(c)

SUPPORTED_RATE_TYPES = frozenset({"fixed"})
SUPPORTED_DAY_COUNTS = frozenset({"30/360"})
SUPPORTED_FREQUENCIES = frozenset({"monthly"})

_PARSERS: dict[str, Callable[[str], object]] = {
    "money": parse_money,
    "date": parse_date,
    "pct": parse_pct,
    "int": parse_int,
    "bool": parse_bool,
}


@dataclass(frozen=True)
class FieldValue:
    value: str
    confidence: Decimal
    label: str
    value_type: str = "text"


@dataclass(frozen=True)
class DocFields:
    doc_id: str
    doc_type: DocType
    fields: Mapping[str, FieldValue]


def classification_flag(doc_id: str, label: str, confidence: Decimal) -> Flag | None:
    """BR-102: a classification below 0.80 is flagged for a person to confirm or change."""
    if confidence >= CLASSIFICATION_THRESHOLD:
        return None
    return Flag(
        FlagCode.LOW_CLASSIFICATION_CONFIDENCE,
        "BR-102",
        f"{label} was classified with confidence {confidence:.2f}, below 0.80. "
        "Confirm or change its type.",
        primary=None,
        doc_id=doc_id,
    )


def duplicate_type_flags(docs: Sequence[tuple[str, DocType, str]]) -> list[Flag]:
    """Two documents of the same required type: ask which one applies (doc_id, type, filename)."""
    flags: list[Flag] = []
    for required in ALWAYS_REQUIRED:
        same = [d for d in docs if d[1] == required]
        for doc_id, _, filename in same[1:]:
            flags.append(
                Flag(
                    FlagCode.DUPLICATE_REQUIRED_TYPE,
                    "BR-101",
                    f"{filename} is a second {LABELS[required]}. Confirm its type or change it.",
                    primary=None,
                    doc_id=doc_id,
                )
            )
    return flags


def run_checks(docs: Sequence[DocFields]) -> list[Flag]:
    """All field-level flags for an extracted package, in a stable order."""
    flags: list[Flag] = []
    flags += _confidence_flags(docs)
    flags += _invalid_value_flags(docs)
    note = _first(docs, DocType.PROMISSORY_NOTE)
    if note is None:
        return flags
    flags += _support_flags(note)
    terms = _terms(note)
    flags += _consistency_flags(docs, note, terms)
    return flags


# BR-102 -------------------------------------------------------------------------------------


def _confidence_flags(docs: Sequence[DocFields]) -> list[Flag]:
    flags = []
    for doc in docs:
        for key, f in doc.fields.items():
            if f.confidence < FIELD_THRESHOLD:
                flags.append(
                    Flag(
                        FlagCode.LOW_CONFIDENCE,
                        "BR-102",
                        f"{f.label} was read with confidence {f.confidence:.2f}, below 0.90. "
                        "Check it against the document.",
                        primary=FieldRef(doc.doc_id, key),
                    )
                )
    return flags


def _invalid_value_flags(docs: Sequence[DocFields]) -> list[Flag]:
    flags = []
    for doc in docs:
        for key, f in doc.fields.items():
            parse = _PARSERS.get(f.value_type)
            if parse is None:
                continue
            try:
                parse(f.value)
            except ValueError:
                flags.append(
                    Flag(
                        FlagCode.INVALID_VALUE,
                        "FR-105",
                        f'{f.label} "{f.value}" is not a valid {f.value_type} value.',
                        primary=FieldRef(doc.doc_id, key),
                    )
                )
    return flags


# BR-104 -------------------------------------------------------------------------------------


def _support_flags(note: DocFields) -> list[Flag]:
    rules = (
        ("rate_type", SUPPORTED_RATE_TYPES, "ARIAL supports fixed rates only"),
        ("day_count", SUPPORTED_DAY_COUNTS, "ARIAL supports the 30/360 day count only"),
        ("payment_frequency", SUPPORTED_FREQUENCIES, "ARIAL supports monthly payments only"),
    )
    flags = []
    for key, allowed, why in rules:
        f = note.fields.get(key)
        if f is not None and f.value.strip().lower() not in allowed:
            flags.append(
                Flag(
                    FlagCode.UNSUPPORTED,
                    "BR-104",
                    f'{f.label} "{f.value}" is not supported: {why}. The loan cannot be activated.',
                    primary=FieldRef(note.doc_id, key),
                )
            )
    return flags


# BR-103 -------------------------------------------------------------------------------------


def _consistency_flags(
    docs: Sequence[DocFields], note: DocFields, terms: NoteTerms | None
) -> list[Flag]:
    flags: list[Flag] = []

    def note_ref(key: str) -> FieldRef:
        return FieldRef(note.doc_id, key)

    borrower = _value(note, "borrower_name")

    # (a) borrower legal name across documents
    if borrower is not None:
        for doc in docs:
            if doc is note or doc.doc_type == DocType.INSURANCE_CERTIFICATE:
                continue
            other = _value(doc, "borrower_name")
            if other is not None and not same_name(other, borrower):
                flags.append(
                    Flag(
                        FlagCode.BORROWER_NAME_MISMATCH,
                        "BR-103(a)",
                        f'Borrower "{other}" on the {LABELS[doc.doc_type]} does not match '
                        f'"{borrower}" on the note.',
                        primary=FieldRef(doc.doc_id, "borrower_name"),
                        related=(note_ref("borrower_name"),),
                    )
                )

    agreement = _first(docs, DocType.LOAN_AGREEMENT)

    # (b) note principal equals agreement loan amount
    if agreement is not None:
        amount, principal = _money(agreement, "loan_amount"), _money(note, "principal")
        if amount is not None and principal is not None and amount != principal:
            flags.append(
                Flag(
                    FlagCode.AMOUNT_MISMATCH,
                    "BR-103(b)",
                    f"Loan amount {money_display(amount)} in the loan agreement differs from the "
                    f"note's principal {money_display(principal)}.",
                    primary=FieldRef(agreement.doc_id, "loan_amount"),
                    related=(note_ref("principal"),),
                )
            )

    # (c) stated installment within 1.00 of the BR-201 payment; (d) maturity is the last due date
    if terms is not None:
        computed = level_payment(terms.principal, terms.annual_rate, terms.amort_months)
        if abs(terms.stated_installment - computed) > INSTALLMENT_TOLERANCE:
            flags.append(
                Flag(
                    FlagCode.INSTALLMENT_MISMATCH,
                    "BR-103(c)",
                    f"Stated installment {money_display(terms.stated_installment)} differs from "
                    f"the computed {money_display(computed)} by more than 1.00.",
                    primary=note_ref("stated_installment"),
                    related=(
                        note_ref("principal"),
                        note_ref("annual_rate"),
                        note_ref("amort_months"),
                    ),
                )
            )
        final_due = schedule_for(terms)[-1].due_date
        if terms.maturity_date != final_due:
            flags.append(
                Flag(
                    FlagCode.MATURITY_MISMATCH,
                    "BR-103(d)",
                    f"Maturity date {terms.maturity_date.isoformat()} differs from the final "
                    f"computed due date {final_due.isoformat()}.",
                    primary=note_ref("maturity_date"),
                    related=(note_ref("first_payment_date"), note_ref("installments")),
                )
            )

    # (e) every named guarantor has a guaranty
    if agreement is not None:
        found = [g for d in docs if (g := _value(d, "guarantor_name")) is not None]
        for name in parse_guarantors(_value(agreement, "guarantors_named")):
            if not any(same_name(name, g) for g in found):
                flags.append(
                    Flag(
                        FlagCode.GUARANTOR_MISMATCH,
                        "BR-103(e)",
                        f"Loan agreement names {name} as guarantor, but no guaranty matches.",
                        primary=FieldRef(agreement.doc_id, "guarantors_named"),
                    )
                )

    # (f) insured name matches the borrower
    insurance = _first(docs, DocType.INSURANCE_CERTIFICATE)
    if insurance is not None and borrower is not None:
        insured = _value(insurance, "insured_name")
        if insured is not None and not same_name(insured, borrower):
            flags.append(
                Flag(
                    FlagCode.INSURED_NAME_MISMATCH,
                    "BR-103(f)",
                    f'Insured name "{insured}" on the certificate of insurance does not match '
                    f'the borrower "{borrower}".',
                    primary=FieldRef(insurance.doc_id, "insured_name"),
                    related=(note_ref("borrower_name"),),
                )
            )

    # (g) the tax ID matches wherever it appears (the application is the reference)
    application = _first(docs, DocType.LOAN_APPLICATION)
    reference = _value(application, "tax_id") if application else None
    if application is not None and reference is not None:
        for doc in docs:
            other = _value(doc, "tax_id")
            if doc is application or other is None:
                continue
            if _digits(other) != _digits(reference):
                flags.append(
                    Flag(
                        FlagCode.TAX_ID_MISMATCH,
                        "BR-103(g)",
                        f"Tax ID {other} on the {LABELS[doc.doc_type]} does not match "
                        f"{reference} on the loan application.",
                        primary=FieldRef(doc.doc_id, "tax_id"),
                        related=(FieldRef(application.doc_id, "tax_id"),),
                    )
                )
    return flags


# helpers --------------------------------------------------------------------------------------


def note_terms(note: DocFields) -> NoteTerms:
    return note_terms_from_fields({k: f.value for k, f in note.fields.items()})


def _terms(note: DocFields) -> NoteTerms | None:
    try:
        return note_terms(note)
    except ValueError:
        return None  # reported as INVALID_VALUE


def _first(docs: Sequence[DocFields], doc_type: DocType) -> DocFields | None:
    return next((d for d in docs if d.doc_type == doc_type), None)


def _value(doc: DocFields | None, key: str) -> str | None:
    if doc is None:
        return None
    f = doc.fields.get(key)
    return f.value if f is not None and f.value.strip() else None


def _money(doc: DocFields, key: str) -> Decimal | None:
    value = _value(doc, key)
    try:
        return parse_money(value) if value is not None else None
    except ValueError:
        return None


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)
