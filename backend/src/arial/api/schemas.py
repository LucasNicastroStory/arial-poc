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


class ContactOut(BaseModel):
    id: uuid.UUID
    role: str
    name: str | None
    organisation: str | None
    title: str | None
    email: str | None
    phone: str | None
    address: str | None


class LoanListItem(BaseModel):
    id: uuid.UUID
    loan_number: str
    borrower: str
    status: Literal["ACTIVE"]
    principal: Money
    annual_rate: str
    activated_at: dt.datetime
    activated_by: str


class LoanSummaryOut(BaseModel):
    id: uuid.UUID
    loan_number: str
    borrower: str
    status: Literal["ACTIVE"]
    principal: Money
    annual_rate: str
    funding_date: dt.date | None
    rm_user_id: str | None
    terms: dict[str, str]
    agreement: dict[str, str]
    contacts: list[ContactOut]
    documents: list[DocumentOut]
    ledger_linked: bool
    ledger_transaction_count: int
    stage_evaluation: Literal["PENDING"]
    intake_id: uuid.UUID
    activated_at: dt.datetime
    activated_by: str
    schedule: list[InstallmentOut]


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
