"""Loan brief (US-12, FR-210): facts payload, writer, fact check, cache and audit (research R4)."""

from __future__ import annotations

import datetime as dt
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from arial.adapters.db.models import LoanBrief
from arial.application.audit import Actor, AgentRun, AuditWriter
from arial.application.loan_service import LoanContext, LoanService, SourcedField
from arial.application.ports import Writer
from arial.domain.brief import (
    MIN_POINTS,
    BriefPoint,
    Dropped,
    Fact,
    Facts,
    SourceRef,
    check_points,
    template_points,
)
from arial.domain.factcheck import display_date
from arial.domain.money import money_display

STAGE_LABELS = {
    "PAID_OFF": "Paid off",
    "IN_DEFAULT": "In default",
    "DEFAULT_PENDING_APPROVAL": "Default pending approval",
    "DEFAULT_REVIEW": "Default review",
    "DELINQUENT": "Delinquent",
    "EARLY_DELINQUENCY": "Early delinquency",
    "MATURING": "Maturing",
    "ONBOARDING": "Onboarding",
    "PERFORMING": "Performing",
}


def _iso(value: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(value.strip())
    except ValueError:
        return None


def _doc(f: SourcedField) -> SourceRef:
    return SourceRef(
        kind="document",
        ref=str(f.field.id),
        label=f"{f.document.filename}, page {f.field.page}",
        document_id=str(f.document.id),
        page=f.field.page,
    )


def _fig(key: str, label: str) -> SourceRef:
    return SourceRef(kind="figure", ref=key, label=label)


def build_facts(
    ctx: LoanContext,
    fields: list[SourcedField],
    rm_name: str | None,
    extra: list[Fact] | None = None,
) -> Facts:
    """Every value the brief may use, formatted as it should print (data-model.md)."""
    snap, loan = ctx.snap, ctx.loan
    by_key: dict[tuple[str, str], SourcedField] = {}
    for f in fields:
        by_key.setdefault((f.field.doc_type, f.field.key), f)
    items: list[Fact] = []

    def doc_fact(key: str, label: str, doc_type: str, field: str, value: str | None = None) -> None:
        src = by_key.get((doc_type, field))
        if src is not None:
            items.append(Fact(key, label, value or src.field.value, _doc(src)))

    def fig(key: str, label: str, value: str, figure: str | None = None) -> None:
        items.append(Fact(key, label, value, _fig(figure or f"figures.{key}", label)))

    doc_fact("borrower", "Borrower", "PROMISSORY_NOTE", "borrower_name", loan.borrower_legal_name)
    doc_fact("loan_number", "Loan number", "PROMISSORY_NOTE", "loan_number", loan.loan_number)
    doc_fact(
        "original_principal",
        "Original principal",
        "PROMISSORY_NOTE",
        "principal",
        money_display(ctx.servicing.principal),
    )
    doc_fact(
        "annual_rate",
        "Interest rate",
        "PROMISSORY_NOTE",
        "annual_rate",
        f"{ctx.servicing.annual_rate.normalize():f}%",
    )
    doc_fact(
        "maturity_date",
        "Maturity date",
        "PROMISSORY_NOTE",
        "maturity_date",
        display_date(ctx.servicing.maturity_date),
    )
    fig("outstanding_principal", "Outstanding principal", money_display(snap.outstanding))
    fig("pct_repaid", "Principal repaid", f"{snap.pct_repaid:.2f}%")
    fig("days_to_maturity", "Days to maturity", str(snap.days_to_maturity))
    if snap.final.balloon:
        fig("balloon_amount", "Balloon payment", money_display(snap.final.payment))
    fig("stage", "Journey stage", STAGE_LABELS[ctx.stage])
    fig("dpd", "Days past due", str(snap.dpd))
    if ctx.stage == "PAID_OFF":
        fig("paid_off", "Paid off", "yes")
    if snap.past_due:
        fig("past_due_total", "Total past due", money_display(snap.total_past_due))
        fig(
            "past_due_installments",
            "Past-due installments",
            money_display(snap.past_due_installments),
        )
        fig("unpaid_late_charges", "Unpaid late charges", money_display(snap.fees_unpaid))
        fig("oldest_past_due", "Oldest past-due date", display_date(snap.past_due[0].due_date))
    if snap.next is not None:
        fig("next_number", "Next installment number", str(snap.next.number))
        fig("next_amount", "Next installment amount", money_display(snap.next.payment))
        fig("next_due", "Next installment due", display_date(snap.next.due_date))
    if ctx.stage != "PAID_OFF":
        fig("payoff", "Payoff estimate", money_display(snap.payoff))
    doc_fact("guarantors", "Guarantors", "LOAN_AGREEMENT", "guarantors_named")
    if rm_name:
        fig("rm", "Relationship manager", rm_name, "loan.rm")
    doc_fact("collateral", "Collateral", "LOAN_AGREEMENT", "collateral_summary")
    doc_fact("insurance_carrier", "Insurer", "INSURANCE_CERTIFICATE", "carrier")
    expiry_src = by_key.get(("INSURANCE_CERTIFICATE", "expiry_date"))
    expiry = _iso(expiry_src.field.value) if expiry_src else None
    if expiry_src and expiry:
        items.append(
            Fact("insurance_expiry", "Insurance expiry", display_date(expiry), _doc(expiry_src))
        )
    fig("ledger_found", "Payment data found", "yes" if snap.ledger_found else "no", "ledger")

    # Attention items (US-12: "what needs attention").
    if snap.past_due:
        n = len(snap.past_due)
        fig(
            "attention_past_due",
            "Past due",
            f"{n} installment{'s' if n != 1 else ''} past due since "
            f"{display_date(snap.past_due[0].due_date)}",
            "figures.past_due",
        )
    if expiry_src and expiry and (expiry - ctx.as_of).days <= 30 and ctx.stage != "PAID_OFF":
        verb = "expired on" if expiry < ctx.as_of else "expires on"
        items.append(
            Fact(
                "attention_insurance",
                "Insurance",
                f"insurance {verb} {display_date(expiry)}",
                _doc(expiry_src),
            )
        )
    if 0 <= snap.days_to_maturity <= 90 and ctx.stage != "PAID_OFF":
        fig(
            "attention_maturity",
            "Maturity",
            f"matures on {display_date(ctx.servicing.maturity_date)}",
            "figures.days_to_maturity",
        )
    live = [c for c in ctx.cases if c.status in ("PENDING_APPROVAL", "APPROVED")]
    for c in live:
        if c.status == "PENDING_APPROVAL":
            text = f"a default case awaits approval (initiated {display_date(c.initiated_on)})"
        else:
            on = c.decided_on or c.initiated_on
            text = f"a default was approved on {display_date(on)}"
        items.append(
            Fact("attention_default", "Default case", text, _fig(f"default_case.{c.id}", text))
        )
    if snap.issues:
        fig("attention_data", "Ledger data issues", f"{len(snap.issues)} ledger data issue(s)")
    items.extend(extra or [])
    return Facts(loan.loan_number, display_date(ctx.as_of), tuple(items))


@dataclass(frozen=True)
class BriefResult:
    row: LoanBrief
    created: bool


class BriefService:
    def __init__(self, session: Session, loans: LoanService, writer: Writer) -> None:
        self.s = session
        self.loans = loans
        self.writer = writer

    def facts(self, loan_id: uuid.UUID) -> tuple[LoanContext, Facts]:
        ctx = self.loans.load(loan_id)
        names = self.loans.user_names()
        rm = names.get(ctx.loan.rm_user_id or "")
        return ctx, build_facts(ctx, self.loans.sourced_fields(ctx.loan), rm)

    def get(self, loan_id: uuid.UUID) -> BriefResult:
        ctx, facts = self.facts(loan_id)
        digest = facts.digest()
        cached = self._cached(ctx.loan.id, digest)
        if cached is not None:
            return BriefResult(cached, False)
        written = self.writer.brief(facts)
        kept, dropped = check_points(written.points, facts)
        if len(kept) < MIN_POINTS:  # top up from the template, still fact-checked
            extra, _ = check_points(template_points(facts), facts)
            kept += [p for p in extra if p.text not in {k.text for k in kept}][
                : MIN_POINTS - len(kept)
            ]
        row = LoanBrief(
            loan_id=ctx.loan.id,
            facts_hash=digest,
            as_of=ctx.as_of,
            points=[self._point(p, facts) for p in kept],
            dropped=[_dropped(d) for d in dropped],
            model_id=written.model_id,
            model_version=written.model_version,
            prompt_version=written.prompt_version,
        )
        try:
            with self.s.begin_nested():
                self.s.add(row)
                self.s.flush()
        except IntegrityError:  # another request wrote the same brief first
            again = self._cached(ctx.loan.id, digest)
            if again is not None:
                return BriefResult(again, False)
            raise
        AuditWriter(self.s).record(
            Actor.system(),
            "BRIEF_GENERATED",
            entity="loan_brief",
            entity_id=row.id,
            loan_id=ctx.loan.id,
            after={
                "as_of": ctx.as_of.isoformat(),
                "facts_hash": digest,
                "points": len(row.points),
                "dropped": row.dropped,
            },
            agent=AgentRun(
                "AG-03", written.model_id, written.model_version, written.prompt_version
            ),
        )
        return BriefResult(row, True)

    def _cached(self, loan_id: uuid.UUID, digest: str) -> LoanBrief | None:
        return self.s.scalar(
            select(LoanBrief).where(LoanBrief.loan_id == loan_id, LoanBrief.facts_hash == digest)
        )

    @staticmethod
    def _point(p: BriefPoint, facts: Facts) -> dict[str, Any]:
        sources: list[dict[str, Any]] = []
        seen: set[tuple[str, ...]] = set()
        for key in p.fact_keys:
            fact = facts.get(key)
            if fact is None:
                continue
            src = fact.source
            # one link per document page, one tag per figure
            ident = (
                ("document", src.document_id or "", str(src.page))
                if src.kind == "document"
                else (src.kind, src.ref)
            )
            if ident in seen:
                continue
            seen.add(ident)
            sources.append(
                {
                    "kind": src.kind,
                    "ref": src.ref,
                    "label": src.label if src.kind == "document" else fact.label,
                    "document_id": src.document_id,
                    "page": src.page,
                }
            )
        return {"text": p.text, "sources": sources}


def _dropped(d: Dropped) -> dict[str, Any]:
    return {"text": d.point.text, "unmatched": list(d.unmatched), "reason": d.reason}
