"""Map loan contexts to F2 response bodies (specs/003-loan-360/contracts/api-f2.md)."""

from __future__ import annotations

import csv
import io
from decimal import Decimal

from arial.adapters.db.models import Contact
from arial.api import schemas as s
from arial.api import views
from arial.application.loan_service import (
    LoanContext,
    LoanService,
    PortfolioRow,
    SourcedField,
)
from arial.domain.money import money_str
from arial.domain.servicing import AppliedInstallment, DataIssue

PAYOFF_LABEL = "Estimate. Confirm with the servicing system before quoting."
NOTICE_ROLES = {"NOTICE_BORROWER", "NOTICE_LENDER"}


def _pct(x: Decimal) -> str:
    return f"{x:.2f}"


def _rate(x: Decimal) -> str:
    return f"{x.normalize():f}"


def source(f: SourcedField) -> s.SourceOut:
    return s.SourceOut(
        field_id=f.field.id,
        document_id=f.document.id,
        filename=f.document.filename,
        doc_type=f.field.doc_type,
        page=f.field.page,
        source_text=f.field.source_text,
        highlight=s.HighlightOut.model_validate(f.field.highlight) if f.field.highlight else None,
    )


def _issues(items: tuple[DataIssue, ...]) -> list[s.DataIssueOut]:
    return [s.DataIssueOut(transaction_id=i.txn_id, message=i.message) for i in items]


def _rm(ctx: LoanContext, names: dict[str, str]) -> s.UserRef | None:
    rid = ctx.loan.rm_user_id
    return s.UserRef(id=rid, name=names.get(rid, rid)) if rid else None


def portfolio_row(r: PortfolioRow) -> s.PortfolioRowOut:
    snap = r.ctx.snap
    rid = r.ctx.loan.rm_user_id
    return s.PortfolioRowOut(
        id=r.ctx.loan.id,
        loan_number=r.ctx.loan.loan_number,
        borrower=r.ctx.loan.borrower_legal_name,
        outstanding_principal=money_str(snap.outstanding),
        stage=r.ctx.stage,
        dpd=snap.dpd,
        bucket=snap.bucket,
        open_alerts=r.open_alerts,
        next_due_date=snap.next.due_date if snap.next else None,
        total_past_due=money_str(snap.total_past_due),
        rm=s.UserRef(id=rid, name=r.rm_name or rid) if rid else None,
    )


def _next(i: AppliedInstallment | None) -> s.NextInstallmentOut | None:
    if i is None:
        return None
    return s.NextInstallmentOut(
        number=i.number,
        due_date=i.due_date,
        payment=money_str(i.payment),
        interest=money_str(i.scheduled.interest),
        principal=money_str(i.scheduled.principal),
        interest_pct=_pct(i.scheduled.interest_pct),
        principal_pct=_pct(i.scheduled.principal_pct),
    )


def loan360(svc: LoanService, ctx: LoanContext) -> s.Loan360Out:
    loan, snap = ctx.loan, ctx.snap
    names = svc.user_names()
    final = snap.final
    balloon = (
        s.BalloonOut(number=final.number, due_date=final.due_date, amount=money_str(final.payment))
        if final.balloon
        else None
    )
    figures = s.KeyFiguresOut(
        original_principal=money_str(ctx.servicing.principal),
        outstanding_principal=money_str(snap.outstanding),
        principal_repaid=money_str(snap.principal_repaid),
        pct_repaid=_pct(snap.pct_repaid),
        interest_paid=money_str(snap.interest_paid),
        annual_rate=_rate(ctx.servicing.annual_rate),
        default_rate=_rate(snap.default_rate) if snap.default_rate is not None else None,
        next_installment=_next(snap.next),
        total_past_due=money_str(snap.total_past_due),
        past_due_installments=money_str(snap.past_due_installments),
        unpaid_late_charges=money_str(snap.fees_unpaid),
        days_to_maturity=snap.days_to_maturity,
        maturity_date=ctx.servicing.maturity_date,
        payoff=money_str(snap.payoff),
        balloon=balloon,
        last_contact=svc.last_contact(loan),
    )
    panels = [
        s.PanelOut(
            id=p.id,
            title=p.title,
            items=[
                s.TermOut(
                    key=f.field.key,
                    label=f.field.label,
                    value=f.field.value,
                    value_type=f.field.value_type,
                    corrected=f.field.value != f.field.original_value,
                    original_value=f.field.original_value,
                    source=source(f),
                )
                for f in p.items
            ],
        )
        for p in svc.panels(loan)
    ]
    return s.Loan360Out(
        id=loan.id,
        loan_number=loan.loan_number,
        borrower=loan.borrower_legal_name,
        status="ACTIVE",
        stage=ctx.stage,
        dpd=snap.dpd,
        bucket=snap.bucket,
        rm=_rm(ctx, names),
        as_of=ctx.as_of,
        funding_date=loan.funding_date,
        ledger_linked=loan.ledger_linked,
        ledger_found=snap.ledger_found,
        data_issues=_issues(snap.issues),
        figures=figures,
        panels=panels,
        documents=[views.document(d) for d in svc.documents(loan)],
        intake_id=loan.intake_id,
        activated_at=loan.activated_at,
        activated_by=loan.activated_by,
    )


def _row(r: AppliedInstallment) -> s.ScheduleRowOut:
    i = r.scheduled
    return s.ScheduleRowOut(
        number=r.number,
        due_date=r.due_date,
        opening_balance=money_str(i.opening_balance),
        payment=money_str(i.payment),
        interest=money_str(i.interest),
        principal=money_str(i.principal),
        closing_balance=money_str(i.closing_balance),
        interest_pct=_pct(i.interest_pct),
        principal_pct=_pct(i.principal_pct),
        status=r.status,
        paid_date=r.paid_date,
        days_late=r.days_late,
        applied=money_str(r.applied),
        late_charge=money_str(r.late_charge),
        late_charge_paid=money_str(r.late_charge_paid),
        balloon=r.balloon,
    )


def schedule(ctx: LoanContext) -> s.ScheduleOut:
    snap = ctx.snap
    return s.ScheduleOut(
        as_of=ctx.as_of,
        ledger_found=snap.ledger_found,
        totals=s.ScheduleTotalsOut(
            interest=money_str(snap.total_interest),
            principal=money_str(ctx.servicing.principal),
            payments=money_str(snap.total_payments),
        ),
        rows=[_row(r) for r in snap.installments],
    )


CSV_COLUMNS = (
    "installment",
    "due_date",
    "payment",
    "interest",
    "principal",
    "interest_pct",
    "principal_pct",
    "ending_balance",
    "status",
    "paid_date",
    "days_late",
    "late_charge",
    "balloon",
)


def schedule_csv(ctx: LoanContext) -> str:
    """FR-207. Column names follow the fixture files, plus status and payment columns."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow([f"# Loan {ctx.loan.loan_number}, as of {ctx.as_of.isoformat()}"])
    w.writerow(CSV_COLUMNS)
    for r in ctx.snap.installments:
        i = r.scheduled
        w.writerow(
            [
                r.number,
                r.due_date.isoformat(),
                money_str(i.payment),
                money_str(i.interest),
                money_str(i.principal),
                _pct(i.interest_pct),
                _pct(i.principal_pct),
                money_str(i.closing_balance),
                r.status,
                r.paid_date.isoformat() if r.paid_date else "",
                "" if r.days_late is None else r.days_late,
                money_str(r.late_charge),
                "yes" if r.balloon else "",
            ]
        )
    return out.getvalue()


def payments(ctx: LoanContext) -> s.PaymentsOut:
    snap = ctx.snap
    return s.PaymentsOut(
        as_of=ctx.as_of,
        ledger_found=snap.ledger_found,
        transactions=[
            s.TxnOut(
                id=a.txn.id,
                effective_date=a.txn.effective_date,
                type=a.txn.type,
                amount=money_str(a.txn.amount),
                installment=a.txn.installment,
                applied=money_str(a.applied),
                excess=money_str(a.excess),
            )
            for a in snap.transactions
        ],
        late_summary=s.LateSummaryOut(
            late_installments_12m=snap.late12,
            assessed=money_str(snap.fees_assessed),
            paid=money_str(snap.fees_paid),
            unpaid=money_str(snap.fees_unpaid),
        ),
        past_due=s.PastDueOut(
            installments=[r.number for r in snap.past_due],
            installment_amount=money_str(snap.past_due_installments),
            late_charges=money_str(snap.fees_unpaid),
            total=money_str(snap.total_past_due),
            dpd=snap.dpd,
            bucket=snap.bucket,
        ),
        issues=_issues(snap.issues),
    )


def payoff(ctx: LoanContext) -> s.PayoffOut:
    snap = ctx.snap
    return s.PayoffOut(
        as_of=ctx.as_of,
        outstanding_principal=money_str(snap.outstanding),
        unpaid_scheduled_interest=money_str(snap.unpaid_sched_interest),
        per_diem=money_str(snap.per_diem),
        days_accrued=snap.days_since_due,
        accrued_interest=money_str(snap.accrued),
        unpaid_late_charges=money_str(snap.fees_unpaid),
        total=money_str(snap.payoff),
        label=PAYOFF_LABEL,
    )


def contacts(svc: LoanService, rows: list[Contact]) -> list[s.ContactOut]:
    sources = svc.contact_sources(rows)
    return [contact(c, sources.get(c.id, [])) for c in rows]


def contact(c: Contact, sources: list[SourcedField]) -> s.ContactOut:
    return s.ContactOut(
        id=c.id,
        role=c.role,
        name=c.name,
        organisation=c.organisation,
        title=c.title,
        email=c.email,
        phone=c.phone,
        address=c.address,
        is_notice=c.role in NOTICE_ROLES,
        origin=c.origin,
        original=c.original,
        updated_by=c.updated_by,
        updated_at=c.updated_at,
        sources=[source(f) for f in sources],
    )
