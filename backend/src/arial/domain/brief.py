"""The loan brief's facts payload, the fact check, and the deterministic template writer (FR-210).

Pure. The application builds the facts from the loan; writers (template or model) turn facts into
points; every point must pass the fact check or it is dropped (03 section 6, rule 2).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

from arial.domain.factcheck import Allowed, Found, unmatched

MIN_POINTS = 5
MAX_POINTS = 8


@dataclass(frozen=True)
class SourceRef:
    kind: str  # document, figure, alert
    ref: str  # field id, figure key or alert key
    label: str
    document_id: str | None = None
    page: int | None = None


@dataclass(frozen=True)
class Fact:
    key: str
    label: str
    value: str  # as the brief should print it
    source: SourceRef


@dataclass(frozen=True)
class Facts:
    loan_number: str
    as_of: str
    items: tuple[Fact, ...]

    def get(self, key: str) -> Fact | None:
        return next((f for f in self.items if f.key == key), None)

    def value(self, key: str) -> str | None:
        fact = self.get(key)
        return fact.value if fact else None

    def canonical(self) -> str:
        return json.dumps(
            {
                "loan_number": self.loan_number,
                "as_of": self.as_of,
                "facts": [asdict(f) for f in self.items],
            },
            sort_keys=True,
            separators=(",", ":"),
        )

    def digest(self) -> str:
        return hashlib.sha256(self.canonical().encode("utf-8")).hexdigest()

    def allowed(self) -> Allowed:
        return Allowed.from_texts([f.value for f in self.items] + [self.as_of])

    def for_model(self) -> dict[str, dict[str, str]]:
        """What a model sees: each fact's label and value, by key. No sources, no IDs."""
        return {f.key: {"label": f.label, "value": f.value} for f in self.items}


@dataclass(frozen=True)
class BriefPoint:
    text: str
    fact_keys: tuple[str, ...]


@dataclass(frozen=True)
class Dropped:
    point: BriefPoint
    unmatched: tuple[str, ...]
    reason: str


def check_points(points: list[BriefPoint], facts: Facts) -> tuple[list[BriefPoint], list[Dropped]]:
    """Keep points whose amounts and dates are all facts and whose sources exist; at most 8."""
    allowed = facts.allowed()
    kept: list[BriefPoint] = []
    dropped: list[Dropped] = []
    for p in points:
        bad: list[Found] = unmatched(p.text, allowed)
        keys = tuple(k for k in p.fact_keys if facts.get(k) is not None)
        if bad:
            dropped.append(Dropped(p, tuple(b.raw for b in bad), "value not in the facts"))
        elif not keys:
            dropped.append(Dropped(p, (), "no source"))
        elif len(kept) >= MAX_POINTS:
            dropped.append(Dropped(p, (), "more than eight points"))
        else:
            kept.append(BriefPoint(p.text, keys))
    return kept, dropped


def template_points(facts: Facts) -> list[BriefPoint]:
    """A deterministic brief built only from the facts (recorded mode, research R4)."""
    v = facts.value
    points: list[BriefPoint] = []

    def add(text: str, *keys: str) -> None:
        points.append(BriefPoint(text, tuple(k for k in keys if facts.get(k))))

    add(
        f"{v('borrower')} borrowed {v('original_principal')} at a fixed {v('annual_rate')} "
        f"(loan {v('loan_number')}). {v('outstanding_principal')} is outstanding, "
        f"{v('pct_repaid')} of principal repaid.",
        "borrower",
        "original_principal",
        "annual_rate",
        "outstanding_principal",
        "pct_repaid",
    )
    if v("balloon_amount"):
        add(
            f"It matures on {v('maturity_date')} with a balloon payment of {v('balloon_amount')}"
            f" ({v('days_to_maturity')} days from the as-of date).",
            "maturity_date",
            "balloon_amount",
            "days_to_maturity",
        )
    else:
        add(
            f"It is fully amortizing and matures on {v('maturity_date')}"
            f" ({v('days_to_maturity')} days from the as-of date).",
            "maturity_date",
            "days_to_maturity",
        )

    stage = v("stage") or "Unknown"
    if v("paid_off") == "yes":
        add("The loan is paid off; nothing is outstanding.", "stage", "outstanding_principal")
    elif v("past_due_total"):
        add(
            f"Stage: {stage}. {v('dpd')} days past due: {v('past_due_total')} is past due "
            f"({v('past_due_installments')} in installments since {v('oldest_past_due')}, "
            f"{v('unpaid_late_charges')} in unpaid late charges).",
            "stage",
            "dpd",
            "past_due_total",
            "past_due_installments",
            "oldest_past_due",
            "unpaid_late_charges",
        )
    else:
        add(f"Stage: {stage}. The loan is current, with nothing past due.", "stage", "dpd")

    if v("next_due"):
        add(
            f"The next installment, number {v('next_number')}, is {v('next_amount')} "
            f"due on {v('next_due')}.",
            "next_number",
            "next_amount",
            "next_due",
        )
    guarantors = v("guarantors")
    people = (
        f"Guaranteed by {guarantors}."
        if guarantors and guarantors.lower() != "none"
        else "There is no guarantor."
    )
    rm = v("rm")
    add(f"{people} The relationship manager is {rm}." if rm else people, "guarantors", "rm")
    attention = [f for f in facts.items if f.key.startswith("attention_")]
    if attention:
        add(
            "Needs attention: " + "; ".join(f.value for f in attention) + ".",
            *(f.key for f in attention),
        )
    if v("ledger_found") == "no":
        add(
            "No payment data was found in the servicing ledger, so every installment due is "
            "shown as unpaid.",
            "ledger_found",
        )
    if v("payoff") and v("paid_off") != "yes":
        add(
            f"Payoff estimate as of {facts.as_of}: {v('payoff')} (an estimate, to be confirmed "
            "with the servicing system).",
            "payoff",
        )
    if v("collateral"):
        add(f"Collateral: {v('collateral')}", "collateral")
    if v("insurance_expiry"):
        add(
            f"Insurance with {v('insurance_carrier')} runs to {v('insurance_expiry')}.",
            "insurance_carrier",
            "insurance_expiry",
        )
    return points[:MAX_POINTS]
