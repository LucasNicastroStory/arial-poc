"""Note terms built from extracted values (02 section 10.2). Pure."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from arial.domain.dates import parse_date
from arial.domain.money import parse_money, parse_pct

NOTE_REQUIRED = (
    "loan_number",
    "borrower_name",
    "principal",
    "annual_rate",
    "first_payment_date",
    "installments",
    "amort_months",
    "maturity_date",
    "stated_installment",
)


@dataclass(frozen=True)
class NoteTerms:
    loan_number: str
    borrower_name: str
    principal: Decimal
    annual_rate: Decimal  # percent points, e.g. 6.50
    rate_type: str
    day_count: str
    payment_frequency: str
    stated_installment: Decimal
    first_payment_date: dt.date
    payment_day: int | None
    installments: int
    amort_months: int
    maturity_date: dt.date
    balloon: bool
    late_charge_pct: Decimal | None
    grace_days: int | None
    default_rate_increment: Decimal | None
    note_date: dt.date | None


def parse_bool(text: str) -> bool:
    value = text.strip().lower()
    if value in {"yes", "y", "true"}:
        return True
    if value in {"no", "n", "false"}:
        return False
    raise ValueError(f"not yes or no: {text!r}")


def parse_int(text: str) -> int:
    try:
        return int(text.strip())
    except ValueError as exc:
        raise ValueError(f"not a whole number: {text!r}") from exc


def _opt(values: Mapping[str, str], key: str) -> str | None:
    value = values.get(key)
    return value if value not in (None, "") else None


def _parse[T](values: Mapping[str, str], key: str, parse: Callable[[str], T]) -> T:
    try:
        return parse(values[key])
    except ValueError as exc:
        raise ValueError(f"{key}: {exc}") from exc


def note_terms_from_fields(values: Mapping[str, str]) -> NoteTerms:
    """Build terms from the note's field values. Raises ValueError naming the bad field."""
    missing = [k for k in NOTE_REQUIRED if not _opt(values, k)]
    if missing:
        raise ValueError(f"missing note fields: {', '.join(missing)}")

    def field[T](key: str, parse: Callable[[str], T]) -> T:
        return _parse(values, key, parse)

    def optional[T](key: str, parse: Callable[[str], T]) -> T | None:
        return _parse(values, key, parse) if _opt(values, key) else None

    return NoteTerms(
        loan_number=values["loan_number"].strip(),
        borrower_name=values["borrower_name"].strip(),
        principal=field("principal", parse_money),
        annual_rate=field("annual_rate", parse_pct),
        rate_type=(values.get("rate_type") or "").strip(),
        day_count=(values.get("day_count") or "").strip(),
        payment_frequency=(values.get("payment_frequency") or "").strip(),
        stated_installment=field("stated_installment", parse_money),
        first_payment_date=field("first_payment_date", parse_date),
        payment_day=optional("payment_day", parse_int),
        installments=field("installments", parse_int),
        amort_months=field("amort_months", parse_int),
        maturity_date=field("maturity_date", parse_date),
        balloon=optional("balloon", parse_bool) or False,
        late_charge_pct=optional("late_charge_pct", parse_pct),
        grace_days=optional("grace_days", parse_int),
        default_rate_increment=optional("default_rate_increment", parse_pct),
        note_date=optional("note_date", parse_date),
    )
