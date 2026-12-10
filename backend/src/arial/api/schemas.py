"""Response and request bodies (specs/002-doc-intake-activation/contracts/api-f1.openapi.yaml)."""

from __future__ import annotations

import datetime as dt
import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field

Money = str  # decimal string with two places, e.g. "1250000.00"


class QueuePackageOut(BaseModel):
    key: str
    borrower: str
    loan_number: str
    principal: Money
    pdf_count: int
    received: dt.date | None
    source: str | None
    note: str | None
    state: Literal["WAITING", "IN_PROGRESS", "ACTIVATED"]
    intake_id: uuid.UUID | None
    intake_status: str | None
    loan_id: uuid.UUID | None


class DocumentOut(BaseModel):
    id: uuid.UUID
    filename: str
    size_bytes: int
    sha256: str
    page_count: int
    doc_type: str | None
    doc_type_confidence: float | None
    doc_type_confirmed_by: str | None
    state: Literal["PENDING", "CLASSIFIED", "EXTRACTED", "SKIPPED", "FAILED"]
    failure_reason: str | None
    late_arrival: bool


class LateFileOut(BaseModel):
    filename: str
    doc_hint: str


class MissingOut(BaseModel):
    doc_type: str
    reason: str


class CompletenessOut(BaseModel):
    found: list[str] = Field(default_factory=list)
    missing: list[MissingOut] = Field(default_factory=list)


class FlagOut(BaseModel):
    id: uuid.UUID
    code: str
    rule: str
    message: str
    status: Literal["OPEN", "RESOLVED"]
    resolution: Literal["CONFIRMED", "CORRECTED", "ACCEPTED"] | None
    reason: str | None
    resolved_by: str | None
    document_id: uuid.UUID | None
    primary_field_id: uuid.UUID | None
    allowed_resolutions: list[Literal["CONFIRM", "CORRECT", "ACCEPT"]]


class IntakeOut(BaseModel):
    id: uuid.UUID
    status: Literal[
        "UPLOADED",
        "CLASSIFYING",
        "CLASSIFICATION_REVIEW",
        "INCOMPLETE",
        "EXTRACTING",
        "DATA_REVIEW",
        "ACTIVE",
        "DECLINED",
    ]
    queue_key: str | None
    borrower: str | None
    loan_number: str | None
    created_by: str
    documents: list[DocumentOut]
    late_files_available: list[LateFileOut]
    completeness: CompletenessOut
    document_flags: list[FlagOut]
    open_flags: int
    can_activate: bool
    processing: bool
    loan_id: uuid.UUID | None
    decline_reason: str | None


class BoxOut(BaseModel):
    x0: float
    top: float
    x1: float
    bottom: float


class HighlightOut(BaseModel):
    page: int
    width: float
    height: float
    boxes: list[BoxOut]


class FieldOut(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    doc_type: str
    filename: str
    key: str
    label: str
    value_type: Literal["text", "date", "money", "pct", "int", "bool"]
    value: str
    original_value: str
    corrected: bool
    confidence: float
    page: int
    source_text: str
    highlight: HighlightOut | None
    flags: list[FlagOut]


class ResolutionIn(BaseModel):
    action: Literal["CONFIRM", "CORRECT", "ACCEPT"]
    value: str | None = Field(default=None, max_length=500)
    reason: str | None = Field(default=None, max_length=500)


class DocTypeIn(BaseModel):
    doc_type: Literal[
        "PROMISSORY_NOTE",
        "LOAN_AGREEMENT",
        "LOAN_APPLICATION",
        "GUARANTY",
        "SECURITY_AGREEMENT",
        "INSURANCE_CERTIFICATE",
        "CLOSING_STATEMENT",
        "OTHER",
    ]


class DeclineIn(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class InstallmentOut(BaseModel):
    number: int
    due_date: dt.date
    opening_balance: Money
    payment: Money
    interest: Money
    principal: Money
    closing_balance: Money
    interest_pct: str
    principal_pct: str


class SourceOut(BaseModel):
    """Where a value came from: document, page and highlighted text (FR-203)."""

    field_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    doc_type: str
    page: int
    source_text: str
    highlight: HighlightOut | None


class ContactOut(BaseModel):
    id: uuid.UUID
    role: str
    name: str | None
    organisation: str | None
    title: str | None
    email: str | None
    phone: str | None
    address: str | None
    is_notice: bool
    origin: Literal["EXTRACTED", "USER"]
    original: dict[str, str | None] | None
    updated_by: str | None
    updated_at: dt.datetime | None
    sources: list[SourceOut]


class ContactIn(BaseModel):
    role: str
    name: str | None = Field(default=None, max_length=200)
    organisation: str | None = Field(default=None, max_length=200)
    title: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=500)


class ContactPatch(BaseModel):
    role: str | None = None
    name: str | None = Field(default=None, max_length=200)
    organisation: str | None = Field(default=None, max_length=200)
    title: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=500)


class UserRef(BaseModel):
    id: str
    name: str


Stage = Literal[
    "PAID_OFF",
    "IN_DEFAULT",
    "DEFAULT_PENDING_APPROVAL",
    "DEFAULT_REVIEW",
    "DELINQUENT",
    "EARLY_DELINQUENCY",
    "MATURING",
    "ONBOARDING",
    "PERFORMING",
]
Bucket = Literal["CURRENT", "1-29", "30-59", "60-89", "90+"]


class PortfolioRowOut(BaseModel):
    id: uuid.UUID
    loan_number: str
    borrower: str
    outstanding_principal: Money
    stage: Stage
    dpd: int
    bucket: Bucket
    open_alerts: int
    next_due_date: dt.date | None
    total_past_due: Money
    rm: UserRef | None


class PortfolioOut(BaseModel):
    as_of: dt.date
    rows: list[PortfolioRowOut]
    queue_waiting: int


class NextInstallmentOut(BaseModel):
    number: int
    due_date: dt.date
    payment: Money
    interest: Money
    principal: Money
    interest_pct: str
    principal_pct: str


class BalloonOut(BaseModel):
    number: int
    due_date: dt.date
    amount: Money


class KeyFiguresOut(BaseModel):
    original_principal: Money
    outstanding_principal: Money
    principal_repaid: Money
    pct_repaid: str
    interest_paid: Money
    annual_rate: str
    default_rate: str | None
    next_installment: NextInstallmentOut | None
    total_past_due: Money
    past_due_installments: Money
    unpaid_late_charges: Money
    days_to_maturity: int
    maturity_date: dt.date
    payoff: Money
    balloon: BalloonOut | None
    last_contact: dt.date | None


class TermOut(BaseModel):
    key: str
    label: str
    value: str
    value_type: str
    corrected: bool
    original_value: str
    source: SourceOut


class PanelOut(BaseModel):
    id: str
    title: str
    items: list[TermOut]


class DataIssueOut(BaseModel):
    transaction_id: str
    message: str


class Loan360Out(BaseModel):
    id: uuid.UUID
    loan_number: str
    borrower: str
    status: Literal["ACTIVE"]
    stage: Stage
    dpd: int
    bucket: Bucket
    rm: UserRef | None
    as_of: dt.date
    funding_date: dt.date | None
    ledger_linked: bool
    ledger_found: bool
    data_issues: list[DataIssueOut]
    figures: KeyFiguresOut
    panels: list[PanelOut]
    documents: list[DocumentOut]
    intake_id: uuid.UUID
    activated_at: dt.datetime
    activated_by: str


class ScheduleRowOut(BaseModel):
    number: int
    due_date: dt.date
    opening_balance: Money
    payment: Money
    interest: Money
    principal: Money
    closing_balance: Money
    interest_pct: str
    principal_pct: str
    status: Literal["PAID", "PAID_LATE", "PAST_DUE", "PARTIALLY_PAID", "DUE_TODAY", "UPCOMING"]
    paid_date: dt.date | None
    days_late: int | None
    applied: Money
    late_charge: Money
    late_charge_paid: Money
    balloon: bool


class ScheduleTotalsOut(BaseModel):
    interest: Money
    principal: Money
    payments: Money


class ScheduleOut(BaseModel):
    as_of: dt.date
    ledger_found: bool
    totals: ScheduleTotalsOut
    rows: list[ScheduleRowOut]


class TxnOut(BaseModel):
    id: str
    effective_date: dt.date
    type: str
    amount: Money
    installment: int
    applied: Money
    excess: Money


class LateSummaryOut(BaseModel):
    late_installments_12m: int
    assessed: Money
    paid: Money
    unpaid: Money


class PastDueOut(BaseModel):
    installments: list[int]
    installment_amount: Money
    late_charges: Money
    total: Money
    dpd: int
    bucket: Bucket


class PaymentsOut(BaseModel):
    as_of: dt.date
    ledger_found: bool
    transactions: list[TxnOut]
    late_summary: LateSummaryOut
    past_due: PastDueOut
    issues: list[DataIssueOut]


class PayoffOut(BaseModel):
    as_of: dt.date
    outstanding_principal: Money
    unpaid_scheduled_interest: Money
    per_diem: Money
    days_accrued: int
    accrued_interest: Money
    unpaid_late_charges: Money
    total: Money
    label: str


class BriefSourceOut(BaseModel):
    kind: Literal["document", "figure", "alert"]
    ref: str
    label: str
    document_id: uuid.UUID | None = None
    page: int | None = None


class BriefPointOut(BaseModel):
    text: str
    sources: list[BriefSourceOut]


class BriefOut(BaseModel):
    as_of: dt.date
    points: list[BriefPointOut]
    model_id: str
    prompt_version: str
    generated_at: dt.datetime
    dropped: int


Severity = Literal["CRITICAL", "HIGH", "WARNING", "INFO"]
AlertStatus = Literal["OPEN", "SNOOZED", "ACTIONED", "DISMISSED", "SUPERSEDED", "RESOLVED"]


class AlertOut(BaseModel):
    id: uuid.UUID
    loan_id: uuid.UUID
    loan_number: str
    borrower: str
    rule: str
    name: str
    anchor: str
    severity: Severity
    owner_role: str
    status: AlertStatus
    due_on: dt.date
    reason: str
    figures: dict[str, str]
    recommended_action: str
    opened_on: dt.date
    closed_on: dt.date | None
    snoozed_until: dt.date | None
    status_reason: str | None
    actioned_by: str | None
    outreach_id: uuid.UUID | None
    communication_id: uuid.UUID | None
    stage: Stage | None = None


class SnoozeIn(BaseModel):
    until: dt.date
    reason: str = Field(min_length=3, max_length=500)


class DismissIn(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class EvaluateOut(BaseModel):
    as_of: dt.date
    loans: int


class DraftIn(BaseModel):
    contact_id: uuid.UUID
    alert_id: uuid.UUID | None = None


class UnmatchedOut(BaseModel):
    value: str
    start: int
    end: int
    field: Literal["subject", "body"]


class OutreachOut(BaseModel):
    id: uuid.UUID
    loan_id: uuid.UUID
    alert_id: uuid.UUID | None
    alert_rule: str | None
    status: Literal["DRAFT", "SENT"]
    to_name: str
    to_address: str
    subject: str
    body: str
    unmatched: list[UnmatchedOut]
    confirmed: list[str]
    can_send: bool
    model_id: str
    prompt_version: str
    sent_at: dt.datetime | None
    communication_id: uuid.UUID | None


class OutreachPatch(BaseModel):
    subject: str | None = Field(default=None, max_length=200)
    body: str | None = Field(default=None, max_length=4000)
    confirm: list[str] = Field(default_factory=list)


CallOutcome = Literal["REACHED", "LEFT_VOICEMAIL", "NO_ANSWER", "PROMISE_TO_PAY", "DISPUTE"]


class CallIn(BaseModel):
    outcome: CallOutcome
    notes: str = Field(default="", max_length=2000)
    contact_id: uuid.UUID | None = None
    alert_id: uuid.UUID | None = None
    promise_date: dt.date | None = None
    promise_amount: str | None = Field(default=None, max_length=20)


class CommunicationOut(BaseModel):
    id: uuid.UUID
    channel: Literal["EMAIL", "CALL"]
    occurred_on: dt.date
    by_user: str
    by_name: str
    contact_id: uuid.UUID | None
    contact_name: str | None
    to_address: str | None
    cc: str | None
    subject: str | None
    body: str | None
    outcome: CallOutcome | None
    notes: str | None
    promise_date: dt.date | None
    promise_amount: Money | None
    alert_id: uuid.UUID | None


class StagePeriodOut(BaseModel):
    stage: Stage
    start: dt.date
    end: dt.date | None


class TimelineEventOut(BaseModel):
    date: dt.date
    kind: Literal[
        "FUNDED", "FIRST_PAYMENT", "LATE_PAYMENT", "PAST_DUE", "EMAIL", "CALL", "DEFAULT", "STAGE"
    ]
    title: str
    detail: str | None
    ref: dict[str, str]


class TimelineOut(BaseModel):
    as_of: dt.date
    stage: Stage
    stages: list[StagePeriodOut]
    events: list[TimelineEventOut]


class PartyOut(BaseModel):
    name: str
    organisation: str | None
    address: str | None
    email: str | None


class PastDueLineOut(BaseModel):
    number: int
    due_date: dt.date
    amount: Money


class EvidenceOut(BaseModel):
    as_of: dt.date
    stage: str
    dpd: int
    lines: list[PastDueLineOut]
    installments_amount: Money
    late_charges: Money
    total: Money
    cure_days: int | None
    default_rate: str | None
    borrower_notice: PartyOut | None
    guarantors: list[PartyOut]


class NoticeOut(BaseModel):
    draft: bool
    notice_date: dt.date
    borrower_name: str
    borrower_address: str
    copies: list[PartyOut]
    lender_name: str
    lender_address: str
    loan_number: str
    note_date: dt.date | None
    original_principal: Money
    lines: list[PastDueLineOut]
    late_charges: Money
    total: Money
    cure_days: int | None
    default_rate: str | None
    reservation: str
    signer_name: str
    signer_title: str
    footer: str


class DefaultCaseSummary(BaseModel):
    id: uuid.UUID
    loan_id: uuid.UUID
    loan_number: str
    borrower: str
    status: Literal["PENDING_APPROVAL", "APPROVED", "REJECTED", "WITHDRAWN"]
    reason: str
    initiated_by: str
    initiated_by_name: str
    initiated_on: dt.date
    decided_by: str | None
    decided_by_name: str | None
    decided_on: dt.date | None
    decision_reason: str | None
    notice_sent_on: dt.date | None
    notice_method: str | None
    notice_document_id: uuid.UUID | None
    dpd: int | None
    total_past_due: Money | None


class DefaultPreviewOut(BaseModel):
    loan_id: uuid.UUID
    eligible: bool
    why: str
    stage: Stage
    evidence: EvidenceOut
    notice: NoticeOut
    cases: list[DefaultCaseSummary]


class DefaultCaseOut(DefaultCaseSummary):
    stage: Stage
    evidence_at_initiation: EvidenceOut | None
    evidence_now: EvidenceOut
    notice: NoticeOut


class InitiateIn(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)


class WithdrawIn(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)


class DecisionIn(BaseModel):
    decision: Literal["APPROVE", "REJECT"]
    reason: str = Field(default="", max_length=2000)


class NoticeSentIn(BaseModel):
    method: Literal["Certified mail", "Courier", "Hand delivery", "Email and certified mail"]
    sent_on: dt.date


class AuditEventOut(BaseModel):
    id: int
    occurred_at: dt.datetime
    actor_type: Literal["USER", "AGENT", "SYSTEM"]
    actor_id: str
    action: str
    entity: str
    entity_id: str
    intake_id: uuid.UUID | None
    loan_id: uuid.UUID | None
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    model_id: str | None
    model_version: str | None
    prompt_version: str | None


class MeOut(BaseModel):
    id: str
    name: str
    role: str
    email: str
    actions: list[str]
    demo_mode: bool


class AsOfIn(BaseModel):
    as_of: dt.date
