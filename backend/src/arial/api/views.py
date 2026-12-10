"""Map service results to response bodies."""

from __future__ import annotations

from typing import Any

from arial.adapters.db.models import AuditEvent, Contact, Document, ExtractedField, FlagRow, Intake
from arial.agents.field_specs import FIELD_SPECS
from arial.api import schemas as s
from arial.application.intake_service import IntakeService, QueueEntry
from arial.application.loan_service import LoanSummary
from arial.domain.intake.flags import ACCEPTABLE, FlagCode
from arial.domain.money import money_str

DOC_ORDER = list(FIELD_SPECS)


def queue_entry(e: QueueEntry) -> s.QueuePackageOut:
    p = e.package
    return s.QueuePackageOut(
        key=p.key,
        borrower=p.borrower,
        loan_number=p.loan_number,
        principal=p.principal,
        pdf_count=len(p.files),
        received=p.received,
        source=p.source,
        note=p.note,
        state=e.state,
        intake_id=e.intake_id,
        intake_status=e.intake_status,
        loan_id=e.loan_id,
    )


def document(d: Document) -> s.DocumentOut:
    return s.DocumentOut(
        id=d.id,
        filename=d.filename,
        size_bytes=d.size_bytes,
        sha256=d.sha256,
        page_count=d.page_count,
        doc_type=d.doc_type,
        doc_type_confidence=float(d.doc_type_confidence)
        if d.doc_type_confidence is not None
        else None,
        doc_type_confirmed_by=d.doc_type_confirmed_by,
        state=d.state,
        failure_reason=d.failure_reason,
        late_arrival=d.late_arrival,
    )


def flag(f: FlagRow) -> s.FlagOut:
    allowed: list[Any] = []
    if f.status == "OPEN" and f.document_id is None:
        allowed = ["CORRECT"]
        if FlagCode(f.code) in ACCEPTABLE:
            allowed = ["CONFIRM", "CORRECT", "ACCEPT"]
    return s.FlagOut(
        id=f.id,
        code=f.code,
        rule=f.rule,
        message=f.message,
        status=f.status,
        resolution=f.resolution,
        reason=f.reason,
        resolved_by=f.resolved_by,
        document_id=f.document_id,
        primary_field_id=f.primary_field_id,
        allowed_resolutions=allowed,
    )


def intake(svc: IntakeService, i: Intake) -> s.IntakeOut:
    docs = svc.documents(i.id)
    flags = svc.flags(i.id)
    open_count = sum(1 for f in flags if f.status == "OPEN")
    borrower = loan_number = None
    if i.queue_key and (pkg := svc.a.queue.package(i.queue_key)):
        borrower, loan_number = pkg.borrower, pkg.loan_number
    else:
        for f in svc.fields(i.id):
            if f.doc_type == "PROMISSORY_NOTE" and f.key == "borrower_name":
                borrower = f.value
            if f.doc_type == "PROMISSORY_NOTE" and f.key == "loan_number":
                loan_number = f.value
    return s.IntakeOut(
        id=i.id,
        status=i.status,
        queue_key=i.queue_key,
        borrower=borrower,
        loan_number=loan_number,
        created_by=i.created_by,
        documents=[document(d) for d in docs],
        late_files_available=[
            s.LateFileOut(filename=n, doc_hint=h) for n, h in svc.late_files_available(i)
        ],
        completeness=s.CompletenessOut.model_validate(i.completeness or {}),
        document_flags=[flag(f) for f in flags if f.document_id is not None],
        open_flags=open_count,
        can_activate=i.status == "DATA_REVIEW" and open_count == 0,
        processing=i.status in ("CLASSIFYING", "EXTRACTING"),
        loan_id=i.loan_id,
        decline_reason=i.decline_reason,
    )


def fields(svc: IntakeService, intake_id: Any) -> list[s.FieldOut]:
    docs = {d.id: d for d in svc.documents(intake_id)}
    flags = svc.flags(intake_id)
    by_field: dict[Any, list[FlagRow]] = {}
    for f in flags:
        if f.primary_field_id is not None:
            by_field.setdefault(f.primary_field_id, []).append(f)
    rows = svc.fields(intake_id)
    first_open = {
        f.primary_field_id: n
        for n, f in enumerate(flags)
        if f.status == "OPEN" and f.primary_field_id
    }

    def order(r: ExtractedField) -> tuple[int, int, int, int]:
        spec_keys = [x.key for x in FIELD_SPECS.get(r.doc_type, ())]
        flagged = first_open.get(r.id)
        return (
            0 if flagged is not None else 1,
            flagged if flagged is not None else 0,
            DOC_ORDER.index(r.doc_type) if r.doc_type in DOC_ORDER else 99,
            spec_keys.index(r.key) if r.key in spec_keys else 99,
        )

    return [_field(r, docs[r.document_id], by_field.get(r.id, [])) for r in sorted(rows, key=order)]


def _field(r: ExtractedField, d: Document, flags: list[FlagRow]) -> s.FieldOut:
    return s.FieldOut(
        id=r.id,
        document_id=r.document_id,
        doc_type=r.doc_type,
        filename=d.filename,
        key=r.key,
        label=r.label,
        value_type=r.value_type,
        value=r.value,
        original_value=r.original_value,
        corrected=r.corrected_by is not None,
        confidence=float(r.confidence),
        page=r.page,
        source_text=r.source_text,
        highlight=s.HighlightOut.model_validate(r.highlight) if r.highlight else None,
        flags=[flag(f) for f in flags],
    )


def contact(c: Contact) -> s.ContactOut:
    return s.ContactOut.model_validate(c, from_attributes=True)


def loan_summary(x: LoanSummary) -> s.LoanSummaryOut:
    loan = x.loan
    return s.LoanSummaryOut(
        id=loan.id,
        loan_number=loan.loan_number,
        borrower=loan.borrower_legal_name,
        status="ACTIVE",
        principal=money_str(loan.principal),
        annual_rate=f"{loan.annual_rate.normalize():f}",
        funding_date=loan.funding_date,
        rm_user_id=loan.rm_user_id,
        terms=loan.terms,
        agreement=loan.agreement,
        contacts=[contact(c) for c in x.contacts],
        documents=[document(d) for d in x.documents],
        ledger_linked=loan.ledger_linked,
        ledger_transaction_count=x.ledger_transaction_count,
        stage_evaluation="PENDING",
        intake_id=loan.intake_id,
        activated_at=loan.activated_at,
        activated_by=loan.activated_by,
        schedule=[
            s.InstallmentOut(
                number=r.number,
                due_date=r.due_date,
                opening_balance=money_str(r.opening_balance),
                payment=money_str(r.payment),
                interest=money_str(r.interest),
                principal=money_str(r.principal),
                closing_balance=money_str(r.closing_balance),
                interest_pct=f"{r.interest_pct:.2f}",
                principal_pct=f"{r.principal_pct:.2f}",
            )
            for r in x.schedule
        ],
    )


def audit_event(e: AuditEvent) -> s.AuditEventOut:
    return s.AuditEventOut.model_validate(e, from_attributes=True)
