"""Payment application, installment status, delinquency, late charges and payoff (BR-202 to BR-208).

Pure and deterministic (Constitution II, III): the as-of date is an argument, money is Decimal,
and nothing here reads a clock, a database or a file.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal

from arial.domain.money import round_half_up
from arial.domain.schedule import ScheduledInstallment

ZERO = Decimal("0.00")
INSTALLMENT_PAYMENT = "INSTALLMENT_PAYMENT"
LATE_CHARGE_PAYMENT = "LATE_CHARGE_PAYMENT"

PAID = "PAID"
PAID_LATE = "PAID_LATE"
PAST_DUE = "PAST_DUE"
PARTIALLY_PAID = "PARTIALLY_PAID"
DUE_TODAY = "DUE_TODAY"
UPCOMING = "UPCOMING"


@dataclass(frozen=True)
class Txn:
    """One servicing-ledger transaction (02 section 10.3)."""

    id: str
    effective_date: dt.date
    type: str
    amount: Decimal
    installment: int


@dataclass(frozen=True)
class ServicingTerms:
    """The note terms the servicing rules need."""

    principal: Decimal
    annual_rate: Decimal  # percent points
    grace_days: int
    late_charge_pct: Decimal  # percent points; 0 when the note has none
    maturity_date: dt.date
    funding_date: dt.date | None
    default_rate_increment: Decimal | None
    balloon: bool  # the final installment is a balloon (N < A, BR-201)


@dataclass(frozen=True)
class AppliedTxn:
    txn: Txn
    applied: Decimal
    excess: Decimal  # not applied anywhere (BR-202 data issue)


@dataclass(frozen=True)
class AppliedInstallment:
    scheduled: ScheduledInstallment
    balloon: bool
    interest_applied: Decimal
    principal_applied: Decimal
    paid_date: dt.date | None
    status: str
    late_charge: Decimal  # assessed as of D (BR-206), 0 when none
    late_charge_paid: Decimal

    @property
    def number(self) -> int:
        return self.scheduled.number

    @property
    def due_date(self) -> dt.date:
        return self.scheduled.due_date

    @property
    def payment(self) -> Decimal:
        return self.scheduled.payment

    @property
    def applied(self) -> Decimal:
        return self.interest_applied + self.principal_applied

    @property
    def unpaid(self) -> Decimal:
        return self.scheduled.payment - self.applied

    @property
    def fully_paid(self) -> bool:
        return self.applied == self.scheduled.payment

    @property
    def days_late(self) -> int | None:
        return (self.paid_date - self.due_date).days if self.paid_date else None

    @property
    def late_charge_unpaid(self) -> Decimal:
        return self.late_charge - self.late_charge_paid


@dataclass(frozen=True)
class DataIssue:
    txn_id: str
    message: str


@dataclass(frozen=True)
class Snapshot:
    """Every computed figure for one loan as of D. Recomputed on read; never stored."""

    as_of: dt.date
    terms: ServicingTerms
    installments: tuple[AppliedInstallment, ...]
    transactions: tuple[AppliedTxn, ...]
    issues: tuple[DataIssue, ...]
    ledger_found: bool
    due_count: int
    dpd: int
    bucket: str
    past_due: tuple[AppliedInstallment, ...]
    past_due_installments: Decimal
    fees_assessed: Decimal
    fees_paid: Decimal
    fees_unpaid: Decimal
    total_past_due: Decimal
    late12: int
    outstanding: Decimal
    principal_repaid: Decimal
    pct_repaid: Decimal
    interest_paid: Decimal
    unpaid_sched_interest: Decimal
    per_diem: Decimal
    days_since_due: int
    accrued: Decimal
    payoff: Decimal
    next: AppliedInstallment | None
    first: AppliedInstallment
    final: AppliedInstallment
    total_interest: Decimal
    total_payments: Decimal
    days_to_maturity: int
    default_rate: Decimal | None


def bucket_for(dpd: int) -> str:
    """BR-204 delinquency bucket."""
    if dpd <= 0:
        return "CURRENT"
    if dpd < 30:
        return "1-29"
    if dpd < 60:
        return "30-59"
    if dpd < 90:
        return "60-89"
    return "90+"


def _status(
    inst: ScheduledInstallment, applied: Decimal, paid: dt.date | None, grace: int, as_of: dt.date
) -> str:
    """BR-203."""
    if applied == inst.payment and paid is not None:
        return PAID if paid <= inst.due_date + dt.timedelta(days=grace) else PAID_LATE
    if as_of < inst.due_date:
        return UPCOMING
    if as_of == inst.due_date:
        return DUE_TODAY
    return PARTIALLY_PAID if applied > ZERO else PAST_DUE


def apply_payments(
    schedule: Sequence[ScheduledInstallment],
    txns: Iterable[Txn],
    terms: ServicingTerms,
    as_of: dt.date,
) -> tuple[tuple[AppliedInstallment, ...], tuple[AppliedTxn, ...], tuple[DataIssue, ...]]:
    """BR-202 payment application, then BR-203 status and BR-206 late charges, as of D."""
    by_number = {i.number: i for i in schedule}
    interest_applied = dict.fromkeys(by_number, ZERO)
    principal_applied = dict.fromkeys(by_number, ZERO)
    paid_date: dict[int, dt.date] = {}
    fee_paid = dict.fromkeys(by_number, ZERO)
    fee_txns: list[Txn] = []
    applied_txns: list[AppliedTxn] = []
    issues: list[DataIssue] = []
    final_number = max(by_number)

    effective = sorted(
        (t for t in txns if t.effective_date <= as_of), key=lambda t: (t.effective_date, t.id)
    )
    for t in effective:
        inst = by_number.get(t.installment)
        if inst is None:
            issues.append(DataIssue(t.id, f"Installment {t.installment} does not exist."))
            applied_txns.append(AppliedTxn(t, ZERO, t.amount))
            continue
        if t.type == LATE_CHARGE_PAYMENT:
            fee_txns.append(t)
            continue
        if t.type != INSTALLMENT_PAYMENT:
            issues.append(DataIssue(t.id, f"Unknown transaction type {t.type}."))
            applied_txns.append(AppliedTxn(t, ZERO, t.amount))
            continue
        n = inst.number
        remaining = t.amount
        to_interest = min(remaining, inst.interest - interest_applied[n])
        interest_applied[n] += to_interest
        remaining -= to_interest
        to_principal = min(remaining, inst.principal - principal_applied[n])
        principal_applied[n] += to_principal
        remaining -= to_principal
        if remaining > ZERO:
            issues.append(
                DataIssue(t.id, f"Overpayment of {remaining} on installment {n} was not applied.")
            )
        if n not in paid_date and interest_applied[n] + principal_applied[n] == inst.payment:
            paid_date[n] = t.effective_date
        applied_txns.append(AppliedTxn(t, t.amount - remaining, remaining))

    rows: list[AppliedInstallment] = []
    for inst in schedule:
        n = inst.number
        applied = interest_applied[n] + principal_applied[n]
        paid = paid_date.get(n)
        is_balloon = terms.balloon and n == final_number
        late = ZERO
        if not is_balloon and terms.late_charge_pct > ZERO:
            cutoff = inst.due_date + dt.timedelta(days=terms.grace_days)
            unpaid_after_grace = paid is None and as_of > cutoff
            paid_after_grace = paid is not None and paid > cutoff
            if unpaid_after_grace or paid_after_grace:
                late = round_half_up(terms.late_charge_pct / 100 * inst.payment)
        rows.append(
            AppliedInstallment(
                scheduled=inst,
                balloon=is_balloon,
                interest_applied=interest_applied[n],
                principal_applied=principal_applied[n],
                paid_date=paid,
                status=_status(inst, applied, paid, terms.grace_days, as_of),
                late_charge=late,
                late_charge_paid=ZERO,
            )
        )

    # Late charge payments apply to the charge of their stated installment, up to the charge.
    final_rows = {r.number: r for r in rows}
    for t in fee_txns:
        row = final_rows[t.installment]
        room = row.late_charge - fee_paid[row.number]
        take = min(room, t.amount)
        fee_paid[row.number] += take
        excess = t.amount - take
        if excess > ZERO:
            issues.append(
                DataIssue(
                    t.id,
                    f"Late charge payment of {excess} on installment "
                    f"{row.number} exceeds the charge and was not applied.",
                )
            )
        applied_txns.append(AppliedTxn(t, take, excess))
    rows = [replace(r, late_charge_paid=fee_paid[r.number]) for r in rows]
    applied_txns.sort(key=lambda a: (a.txn.effective_date, a.txn.id))
    return tuple(rows), tuple(applied_txns), tuple(issues)


def snapshot(
    schedule: Sequence[ScheduledInstallment],
    txns: Iterable[Txn] | None,
    terms: ServicingTerms,
    as_of: dt.date,
) -> Snapshot:
    """Every figure in 04 section 6 for one loan as of D (BR-202 to BR-208)."""
    ledger_found = txns is not None
    rows, applied_txns, issues = apply_payments(schedule, txns or (), terms, as_of)

    due = [r for r in rows if r.due_date <= as_of]
    past_due = tuple(r for r in rows if as_of > r.due_date and not r.fully_paid)
    dpd = (as_of - past_due[0].due_date).days if past_due else 0
    past_due_amount = sum((r.unpaid for r in past_due), ZERO)
    fees_assessed = sum((r.late_charge for r in rows), ZERO)
    fees_paid = sum((r.late_charge_paid for r in rows), ZERO)
    fees_unpaid = fees_assessed - fees_paid
    year_ago = as_of - dt.timedelta(days=365)
    late12 = sum(1 for r in rows if year_ago < r.due_date <= as_of and r.late_charge > ZERO)

    principal_repaid = sum((r.principal_applied for r in rows), ZERO)
    interest_paid = sum((r.interest_applied for r in rows), ZERO)
    outstanding = terms.principal - principal_repaid
    pct_repaid = round_half_up(principal_repaid / terms.principal * 100)
    unpaid_sched_interest = sum((r.scheduled.interest - r.interest_applied for r in due), ZERO)
    per_diem = round_half_up(outstanding * terms.annual_rate / 100 / 360)
    last_due = due[-1].due_date if due else (terms.funding_date or as_of)
    days_since_due = max((as_of - last_due).days, 0)
    accrued = per_diem * days_since_due
    payoff = outstanding + unpaid_sched_interest + accrued + fees_unpaid

    upcoming = [r for r in rows if r.due_date >= as_of]
    nxt = upcoming[0] if upcoming and outstanding > ZERO else None
    default_rate = (
        terms.annual_rate + terms.default_rate_increment
        if terms.default_rate_increment is not None
        else None
    )
    return Snapshot(
        as_of=as_of,
        terms=terms,
        installments=rows,
        transactions=applied_txns,
        issues=issues,
        ledger_found=ledger_found,
        due_count=len(due),
        dpd=dpd,
        bucket=bucket_for(dpd),
        past_due=past_due,
        past_due_installments=past_due_amount,
        fees_assessed=fees_assessed,
        fees_paid=fees_paid,
        fees_unpaid=fees_unpaid,
        total_past_due=past_due_amount + fees_unpaid,
        late12=late12,
        outstanding=outstanding,
        principal_repaid=principal_repaid,
        pct_repaid=pct_repaid,
        interest_paid=interest_paid,
        unpaid_sched_interest=unpaid_sched_interest,
        per_diem=per_diem,
        days_since_due=days_since_due,
        accrued=accrued,
        payoff=payoff,
        next=nxt,
        first=rows[0],
        final=rows[-1],
        total_interest=sum((r.scheduled.interest for r in rows), ZERO),
        total_payments=sum((r.scheduled.payment for r in rows), ZERO),
        days_to_maturity=(terms.maturity_date - as_of).days,
        default_rate=default_rate,
    )
