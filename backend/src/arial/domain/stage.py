"""Journey stage as of a date, and stage history (BR-301). Pure."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from arial.domain.schedule import ScheduledInstallment
from arial.domain.servicing import ServicingTerms, Snapshot, Txn, snapshot

PAID_OFF = "PAID_OFF"
IN_DEFAULT = "IN_DEFAULT"
DEFAULT_PENDING_APPROVAL = "DEFAULT_PENDING_APPROVAL"
DEFAULT_REVIEW = "DEFAULT_REVIEW"
DELINQUENT = "DELINQUENT"
EARLY_DELINQUENCY = "EARLY_DELINQUENCY"
MATURING = "MATURING"
ONBOARDING = "ONBOARDING"
PERFORMING = "PERFORMING"

STAGES = (
    PAID_OFF,
    IN_DEFAULT,
    DEFAULT_PENDING_APPROVAL,
    DEFAULT_REVIEW,
    DELINQUENT,
    EARLY_DELINQUENCY,
    MATURING,
    ONBOARDING,
    PERFORMING,
)


@dataclass(frozen=True)
class CaseDates:
    """The dates a default case changed status. Only what the stage rule needs."""

    initiated: dt.date
    approved: dt.date | None = None
    closed: dt.date | None = None  # rejected or withdrawn

    def state_on(self, day: dt.date) -> str | None:
        """'APPROVED', 'PENDING' or None for this case as of `day`."""
        if day < self.initiated:
            return None
        if self.approved is not None and day >= self.approved:
            return "APPROVED"
        if self.closed is not None and day >= self.closed:
            return None
        return "PENDING"

    def dates(self) -> list[dt.date]:
        return [d for d in (self.initiated, self.approved, self.closed) if d is not None]


def case_state(cases: Iterable[CaseDates], day: dt.date) -> str | None:
    states = {c.state_on(day) for c in cases}
    if "APPROVED" in states:
        return "APPROVED"
    if "PENDING" in states:
        return "PENDING"
    return None


def stage_of(snap: Snapshot, case: str | None) -> str:
    """BR-301: the first matching row, top to bottom."""
    if snap.outstanding == Decimal("0.00"):
        return PAID_OFF
    if case == "APPROVED":
        return IN_DEFAULT
    if case == "PENDING":
        return DEFAULT_PENDING_APPROVAL
    if snap.dpd >= 90:
        return DEFAULT_REVIEW
    if snap.dpd >= 30:
        return DELINQUENT
    if snap.dpd >= 1:
        return EARLY_DELINQUENCY
    if snap.days_to_maturity <= 90:
        return MATURING
    if snap.due_count == 0:
        return ONBOARDING
    return PERFORMING


def event_dates(
    schedule: Sequence[ScheduledInstallment],
    txns: Iterable[Txn],
    terms: ServicingTerms,
    cases: Iterable[CaseDates],
    start: dt.date,
    as_of: dt.date,
) -> list[dt.date]:
    """BR-301 event dates between `start` (the funding date) and D, inclusive and sorted."""
    days = {start, terms.maturity_date - dt.timedelta(days=90)}
    for inst in schedule:
        for offset in (0, 1, 30, 90):
            days.add(inst.due_date + dt.timedelta(days=offset))
    days.update(t.effective_date for t in txns)
    for c in cases:
        days.update(c.dates())
    return sorted(d for d in days if start <= d <= as_of)


def stage_history(
    schedule: Sequence[ScheduledInstallment],
    txns: Sequence[Txn] | None,
    terms: ServicingTerms,
    cases: Sequence[CaseDates],
    as_of: dt.date,
    *,
    snap: Callable[[dt.date], Snapshot] | None = None,
) -> list[tuple[str, dt.date]]:
    """Stage on every event date from funding to D, consecutive repeats merged (BR-301)."""
    start = terms.funding_date or schedule[0].due_date
    history: list[tuple[str, dt.date]] = []
    for day in event_dates(schedule, txns or (), terms, cases, start, as_of):
        s = snap(day) if snap else snapshot(schedule, txns, terms, day)
        stage = stage_of(s, case_state(cases, day))
        if not history or history[-1][0] != stage:
            history.append((stage, day))
    return history
