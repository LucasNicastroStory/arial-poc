"""Alert rules AL-01 to AL-10 as of D (BR-302 to BR-304). Pure.

`evaluate` returns what should be open now. The application reconciles that with stored alerts
(create, reopen, supersede, resolve) so re-evaluating never duplicates an alert (BR-303).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import Decimal

from arial.domain.factcheck import display_date
from arial.domain.money import money_display
from arial.domain.servicing import Snapshot, Txn

SEVERITY_ORDER = ("CRITICAL", "HIGH", "WARNING", "INFO")
DELINQUENCY = ("AL-03", "AL-04", "AL-05", "AL-06")
SUPERSEDED_ON_DEFAULT = ("AL-03", "AL-04", "AL-05", "AL-06", "AL-09")  # BR-405


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    severity: str
    owner: str
    action: str


RULES: dict[str, Rule] = {
    r.id: r
    for r in (
        Rule("AL-01", "Welcome", "INFO", "rm", "Welcome email or call"),
        Rule("AL-02", "First payment reminder", "INFO", "rm", "Reminder email"),
        Rule("AL-03", "Past grace", "WARNING", "rm", "Courtesy call and late-notice email"),
        Rule(
            "AL-04", "30 days past due", "HIGH", "collections", "Formal delinquency email and call"
        ),
        Rule(
            "AL-05",
            "60 days past due",
            "HIGH",
            "collections",
            "Demand email; prepare for default review",
        ),
        Rule("AL-06", "Default review", "CRITICAL", "collections", "Review for default"),
        Rule(
            "AL-07",
            "Maturity approaching",
            "WARNING",
            "rm",
            "Renewal or payoff conversation",
        ),
        Rule(
            "AL-08",
            "Insurance expiring",
            "WARNING",
            "rm",
            "Request a renewed certificate from the borrower or agent",
        ),
        Rule("AL-09", "Broken promise", "HIGH", "collections", "Follow-up call"),
        Rule(
            "AL-10",
            "Send notice of default",
            "HIGH",
            "collections",
            "Send the notice and mark it as sent",
        ),
    )
}


@dataclass(frozen=True)
class Promise:
    id: str
    made_on: dt.date
    due_on: dt.date
    amount: Decimal


@dataclass(frozen=True)
class ApprovedCase:
    id: str
    approved_on: dt.date
    notice_sent: bool


@dataclass(frozen=True)
class AlertInputs:
    as_of: dt.date
    snap: Snapshot
    stage: str
    txns: tuple[Txn, ...]
    funding_date: dt.date | None
    activated_on: dt.date | None
    insurance_expiry: dt.date | None
    case_state: str | None  # PENDING, APPROVED or None as of D
    approved_case: ApprovedCase | None = None
    promises: tuple[Promise, ...] = ()


@dataclass(frozen=True)
class AlertHit:
    rule: str
    anchor: str
    due: dt.date
    reason: str
    figures: dict[str, str] = field(default_factory=dict)

    @property
    def severity(self) -> str:
        return RULES[self.rule].severity

    @property
    def owner(self) -> str:
        return RULES[self.rule].owner


def _received_after(txns: Iterable[Txn], after: dt.date, as_of: dt.date) -> Decimal:
    return sum((t.amount for t in txns if after < t.effective_date <= as_of), Decimal("0.00"))


def evaluate(i: AlertInputs) -> list[AlertHit]:
    """The alerts that fire as of D, in rule order (BR-302)."""
    s, d = i.snap, i.as_of
    hits: list[AlertHit] = []
    paid_off = i.stage == "PAID_OFF"
    in_default = i.case_state == "APPROVED"  # BR-405: these alerts end once default is approved
    grace = s.terms.grace_days

    # AL-01 Welcome: activated and funded within the last 30 days.
    if i.funding_date and 0 <= (d - i.funding_date).days <= 30 and not paid_off:
        activated = i.activated_on or d
        hits.append(
            AlertHit(
                "AL-01",
                "activation",
                activated + dt.timedelta(days=5),
                f"Funded on {display_date(i.funding_date)}, "
                f"{(d - i.funding_date).days} days before the as-of date.",
                {"funding_date": i.funding_date.isoformat()},
            )
        )

    # AL-02 First payment reminder: first due date within the next 10 days and not paid.
    first = s.installments[0]
    days_to_first = (first.due_date - d).days
    if 0 <= days_to_first <= 10 and not first.fully_paid:
        hits.append(
            AlertHit(
                "AL-02",
                str(first.number),
                first.due_date - dt.timedelta(days=3),
                f"First installment of {money_display(first.payment)} is due on "
                f"{display_date(first.due_date)}, in {days_to_first} days.",
                {"amount": money_display(first.payment), "due_date": first.due_date.isoformat()},
            )
        )

    # AL-03 to AL-06 delinquency, anchored on the oldest past-due installment.
    if s.past_due and not in_default:
        anchor = str(s.past_due[0].number)
        why = (
            f"{s.dpd} days past due since {display_date(s.past_due[0].due_date)}: "
            f"{money_display(s.total_past_due)} past due "
            f"({money_display(s.past_due_installments)} in installments, "
            f"{money_display(s.fees_unpaid)} in late charges)."
        )
        figures = {
            "dpd": str(s.dpd),
            "total_past_due": money_display(s.total_past_due),
            "past_due_installments": money_display(s.past_due_installments),
            "unpaid_late_charges": money_display(s.fees_unpaid),
            "oldest_due": s.past_due[0].due_date.isoformat(),
        }
        rule = None
        if s.dpd >= 90:
            rule = "AL-06"
        elif s.dpd >= 60:
            rule = "AL-05"
        elif s.dpd >= 30:
            rule = "AL-04"
        elif s.dpd > grace:
            rule = "AL-03"
        if rule and not paid_off:
            hits.append(AlertHit(rule, anchor, d, why, figures))

    # AL-07 Maturity approaching.
    if s.days_to_maturity <= 90 and i.stage not in ("IN_DEFAULT", "PAID_OFF"):
        maturity = s.terms.maturity_date
        text = f"Matures on {display_date(maturity)}, in {s.days_to_maturity} days."
        figures = {"maturity_date": maturity.isoformat(), "days": str(s.days_to_maturity)}
        if s.final.balloon:
            text += f" Balloon payment of {money_display(s.final.payment)}."
            figures["balloon"] = money_display(s.final.payment)
        hits.append(
            AlertHit("AL-07", maturity.isoformat(), maturity - dt.timedelta(days=60), text, figures)
        )

    # AL-08 Insurance expiring within 30 days, or already expired.
    if i.insurance_expiry and (i.insurance_expiry - d).days <= 30 and not paid_off:
        exp = i.insurance_expiry
        when = (
            f"expired on {display_date(exp)}"
            if exp < d
            else f"expires on {display_date(exp)}, in {(exp - d).days} days"
        )
        hits.append(
            AlertHit(
                "AL-08",
                exp.isoformat(),
                exp,
                f"The insurance certificate {when}.",
                {"expiry_date": exp.isoformat()},
            )
        )

    # AL-09 Broken promise: the date passed and less than promised arrived after the promise.
    for p in i.promises if not in_default else ():
        if p.due_on < d:
            got = _received_after(i.txns, p.made_on, d)
            if got < p.amount and not paid_off:
                hits.append(
                    AlertHit(
                        "AL-09",
                        p.id,
                        d,
                        f"Promised {money_display(p.amount)} by {display_date(p.due_on)} "
                        f"(promise made {display_date(p.made_on)}); "
                        f"{money_display(got)} received since.",
                        {
                            "promised": money_display(p.amount),
                            "promised_by": p.due_on.isoformat(),
                            "received": money_display(got),
                        },
                    )
                )

    # AL-10 Send notice of default: approved and the notice not yet marked as sent.
    c = i.approved_case
    if c is not None and not c.notice_sent:
        hits.append(
            AlertHit(
                "AL-10",
                c.id,
                c.approved_on + dt.timedelta(days=2),
                f"Default approved on {display_date(c.approved_on)}; the notice has not been "
                "marked as sent.",
                {"approved_on": c.approved_on.isoformat()},
            )
        )
    return hits


def sort_key(severity: str, due: dt.date) -> tuple[int, dt.date]:
    """Severity first, then due date (US-15)."""
    return (SEVERITY_ORDER.index(severity), due)
