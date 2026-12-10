"""BR-201 contractual schedule. Pure and deterministic."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal

from arial.domain.dates import add_months
from arial.domain.money import round_half_up
from arial.domain.terms import NoteTerms

HUNDRED = Decimal(100)
TWELVE = Decimal(12)


@dataclass(frozen=True)
class ScheduledInstallment:
    number: int
    due_date: dt.date
    opening_balance: Decimal
    payment: Decimal
    interest: Decimal
    principal: Decimal
    closing_balance: Decimal
    interest_pct: Decimal
    principal_pct: Decimal


def monthly_rate(annual_rate_pct: Decimal) -> Decimal:
    """r = annual rate / 12, with the annual rate given in percent points."""
    return annual_rate_pct / HUNDRED / TWELVE


def level_payment(principal: Decimal, annual_rate_pct: Decimal, amort_months: int) -> Decimal:
    """PMT = round(P * r / (1 - (1 + r)^-A)). A zero rate divides principal evenly."""
    if amort_months <= 0:
        raise ValueError("amortization period must be at least one month")
    r = monthly_rate(annual_rate_pct)
    if r == 0:
        return round_half_up(principal / amort_months)
    return round_half_up(principal * r / (1 - (1 + r) ** -amort_months))


def build_schedule(
    principal: Decimal,
    annual_rate_pct: Decimal,
    installments: int,
    amort_months: int,
    first_payment_date: dt.date,
) -> list[ScheduledInstallment]:
    """Every installment of the contractual schedule (BR-201)."""
    if installments <= 0:
        raise ValueError("number of installments must be at least one")
    r = monthly_rate(annual_rate_pct)
    pmt = level_payment(principal, annual_rate_pct, amort_months)
    rows: list[ScheduledInstallment] = []
    balance = principal
    for k in range(1, installments + 1):
        interest = round_half_up(balance * r)
        if k < installments:
            principal_part, payment = pmt - interest, pmt
        else:  # the final installment repays the whole opening balance (the balloon when N < A)
            principal_part, payment = balance, interest + balance
        closing = balance - principal_part
        rows.append(
            ScheduledInstallment(
                number=k,
                due_date=add_months(first_payment_date, k - 1),
                opening_balance=balance,
                payment=payment,
                interest=interest,
                principal=principal_part,
                closing_balance=closing,
                interest_pct=_pct(interest, payment),
                principal_pct=_pct(principal_part, payment),
            )
        )
        balance = closing
    return rows


def schedule_for(terms: NoteTerms) -> list[ScheduledInstallment]:
    return build_schedule(
        terms.principal,
        terms.annual_rate,
        terms.installments,
        terms.amort_months,
        terms.first_payment_date,
    )


def _pct(part: Decimal, whole: Decimal) -> Decimal:
    return round_half_up(part / whole * HUNDRED) if whole else Decimal("0.00")
