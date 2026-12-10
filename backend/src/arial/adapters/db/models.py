"""Database models (specs/00x-*/data-model.md); the migrations match."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ROLES = ("ops_analyst", "rm", "collections", "credit_officer", "auditor")
INTAKE_STATUSES = (
    "UPLOADED",
    "CLASSIFYING",
    "CLASSIFICATION_REVIEW",
    "INCOMPLETE",
    "EXTRACTING",
    "DATA_REVIEW",
    "ACTIVE",
    "DECLINED",
)
DOC_TYPES = (
    "PROMISSORY_NOTE",
    "LOAN_AGREEMENT",
    "LOAN_APPLICATION",
    "GUARANTY",
    "SECURITY_AGREEMENT",
    "INSURANCE_CERTIFICATE",
    "CLOSING_STATEMENT",
    "OTHER",
)
DOC_STATES = ("PENDING", "CLASSIFIED", "EXTRACTED", "SKIPPED", "FAILED")
VALUE_TYPES = ("text", "date", "money", "pct", "int", "bool")
FLAG_CODES = (
    "LOW_CONFIDENCE",
    "SOURCE_NOT_FOUND",
    "INVALID_VALUE",
    "BORROWER_NAME_MISMATCH",
    "AMOUNT_MISMATCH",
    "INSTALLMENT_MISMATCH",
    "MATURITY_MISMATCH",
    "GUARANTOR_MISMATCH",
    "INSURED_NAME_MISMATCH",
    "TAX_ID_MISMATCH",
    "UNSUPPORTED",
    "LOW_CLASSIFICATION_CONFIDENCE",
    "DUPLICATE_REQUIRED_TYPE",
)
CONTACT_ROLES = (
    "BORROWER_PRIMARY",
    "BORROWER_SECONDARY",
    "SIGNER",
    "GUARANTOR",
    "NOTICE_BORROWER",
    "NOTICE_LENDER",
    "INSURANCE_AGENT",
    "BANK_RM",
)
CONTACT_ORIGINS = ("EXTRACTED", "USER")
DEFAULT_CASE_STATUSES = ("PENDING_APPROVAL", "APPROVED", "REJECTED", "WITHDRAWN")
ALERT_STATUSES = ("OPEN", "SNOOZED", "ACTIONED", "DISMISSED", "SUPERSEDED", "RESOLVED")
SEVERITIES = ("INFO", "WARNING", "HIGH", "CRITICAL")
CHANNELS = ("EMAIL", "CALL")
CALL_OUTCOMES = ("REACHED", "LEFT_VOICEMAIL", "NO_ANSWER", "PROMISE_TO_PAY", "DISPUTE")
OUTREACH_STATUSES = ("DRAFT", "SENT")
MAX_FILE_BYTES = 25 * 1024 * 1024


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Base(DeclarativeBase):
    pass


def _now() -> Any:
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"role IN {ROLES!r}", name="users_role_allowed"),
        CheckConstraint("email LIKE '%.example'", name="users_email_synthetic"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)


class Intake(Base):
    __tablename__ = "intakes"
    __table_args__ = (
        CheckConstraint(_in("status", INTAKE_STATUSES), name="intakes_status_allowed"),
        CheckConstraint(
            "(declined_at IS NULL) = (decline_reason IS NULL) "
            "AND (decline_reason IS NULL OR length(decline_reason) >= 3)",
            name="intakes_decline_reason",
        ),
        Index(
            "intakes_one_live_per_package",
            "queue_key",
            unique=True,
            postgresql_where=text("queue_key IS NOT NULL AND status <> 'DECLINED'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    status: Mapped[str] = mapped_column(String, nullable=False, default="UPLOADED")
    queue_key: Mapped[str | None] = mapped_column(String, nullable=True)
    created_by: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[dt.datetime] = _now()
    submitted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    loan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    declined_by: Mapped[str | None] = mapped_column(String)
    declined_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    decline_reason: Mapped[str | None] = mapped_column(Text)
    completeness: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("intake_id", "sha256", name="documents_unique_file_per_intake"),
        CheckConstraint(
            f"size_bytes BETWEEN 1 AND {MAX_FILE_BYTES}", name="documents_size_allowed"
        ),
        CheckConstraint("length(sha256) = 64", name="documents_sha256_length"),
        CheckConstraint(
            f"doc_type IS NULL OR {_in('doc_type', DOC_TYPES)}", name="documents_doc_type_allowed"
        ),
        CheckConstraint(
            "doc_type_confidence IS NULL OR doc_type_confidence BETWEEN 0 AND 1",
            name="documents_confidence_range",
        ),
        CheckConstraint(_in("state", DOC_STATES), name="documents_state_allowed"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    intake_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("intakes.id"), nullable=False)
    loan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(String, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False)
    doc_type: Mapped[str | None] = mapped_column(String)
    doc_type_confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    doc_type_confirmed_by: Mapped[str | None] = mapped_column(String)
    state: Mapped[str] = mapped_column(String, nullable=False, default="PENDING")
    failure_reason: Mapped[str | None] = mapped_column(Text)
    late_arrival: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    added_by: Mapped[str] = mapped_column(String, nullable=False)
    added_at: Mapped[dt.datetime] = _now()


class ExtractedField(Base):
    __tablename__ = "extracted_fields"
    __table_args__ = (
        UniqueConstraint("document_id", "key", name="extracted_fields_one_per_key"),
        CheckConstraint(_in("value_type", VALUE_TYPES), name="extracted_fields_type_allowed"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="extracted_fields_confidence_range"),
        CheckConstraint("page >= 1", name="extracted_fields_page_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    intake_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("intakes.id"), nullable=False)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id"), nullable=False)
    doc_type: Mapped[str] = mapped_column(String, nullable=False)
    key: Mapped[str] = mapped_column(String, nullable=False)
    label: Mapped[str] = mapped_column(String, nullable=False)
    value_type: Mapped[str] = mapped_column(String, nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    original_value: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    page: Mapped[int] = mapped_column(Integer, nullable=False)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_found: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    highlight: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    corrected_by: Mapped[str | None] = mapped_column(String)
    corrected_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class FlagRow(Base):
    __tablename__ = "flags"
    __table_args__ = (
        CheckConstraint(_in("code", FLAG_CODES), name="flags_code_allowed"),
        CheckConstraint("status IN ('OPEN', 'RESOLVED')", name="flags_status_allowed"),
        CheckConstraint(
            "resolution IS NULL OR resolution IN ('CONFIRMED', 'CORRECTED', 'ACCEPTED')",
            name="flags_resolution_allowed",
        ),
        CheckConstraint(
            "NOT (code = 'UNSUPPORTED' AND resolution IN ('CONFIRMED', 'ACCEPTED'))",
            name="flags_unsupported_not_accepted",
        ),
        CheckConstraint(
            "resolution <> 'ACCEPTED' OR length(reason) >= 3", name="flags_accept_needs_reason"
        ),
        CheckConstraint(
            "(status = 'OPEN') = (resolution IS NULL)", name="flags_resolution_matches_status"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    intake_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("intakes.id"), nullable=False)
    code: Mapped[str] = mapped_column(String, nullable=False)
    rule: Mapped[str] = mapped_column(String, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    primary_field_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("extracted_fields.id"))
    related_field_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(Uuid), nullable=False, default=list
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("documents.id"))
    status: Mapped[str] = mapped_column(String, nullable=False, default="OPEN")
    resolution: Mapped[str | None] = mapped_column(String)
    reason: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[str | None] = mapped_column(String)
    resolved_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[dt.datetime] = _now()


class Loan(Base):
    __tablename__ = "loans"
    __table_args__ = (
        CheckConstraint("status IN ('ACTIVE')", name="loans_status_allowed"),
        CheckConstraint("stage_evaluation IN ('PENDING')", name="loans_stage_evaluation_allowed"),
        CheckConstraint("principal > 0", name="loans_principal_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    loan_number: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    borrower_legal_name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="ACTIVE")
    principal: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    annual_rate: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    terms: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    agreement: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    rm_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    funding_date: Mapped[dt.date | None] = mapped_column(Date)
    ledger_linked: Mapped[bool] = mapped_column(Boolean, nullable=False)
    intake_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("intakes.id"), nullable=False, unique=True
    )
    activated_by: Mapped[str] = mapped_column(String, nullable=False)
    activated_at: Mapped[dt.datetime] = _now()
    stage_evaluation: Mapped[str] = mapped_column(String, nullable=False, default="PENDING")
    activated_on: Mapped[dt.date | None] = mapped_column(Date)  # as-of date at activation


class Contact(Base):
    __tablename__ = "contacts"
    __table_args__ = (
        CheckConstraint(_in("role", CONTACT_ROLES), name="contacts_role_allowed"),
        CheckConstraint(_in("origin", CONTACT_ORIGINS), name="contacts_origin_allowed"),
        CheckConstraint("email IS NULL OR email LIKE '%.example'", name="contacts_email_synthetic"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    loan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loans.id"), nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str | None] = mapped_column(String)
    organisation: Mapped[str | None] = mapped_column(String)
    title: Mapped[str | None] = mapped_column(String)
    email: Mapped[str | None] = mapped_column(String)
    phone: Mapped[str | None] = mapped_column(String)
    address: Mapped[str | None] = mapped_column(String)
    source_field_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(Uuid), nullable=False, default=list
    )
    origin: Mapped[str] = mapped_column(
        String, nullable=False, default="EXTRACTED", server_default="EXTRACTED"
    )
    original: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    updated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class DefaultCase(Base):
    """Payment default cases (BR-401 to BR-405). Read-only in F2; F4 writes them."""

    __tablename__ = "default_cases"
    __table_args__ = (
        CheckConstraint(_in("status", DEFAULT_CASE_STATUSES), name="default_cases_status_allowed"),
        CheckConstraint("length(reason) >= 3", name="default_cases_reason_present"),
        Index(
            "default_cases_one_live_per_loan",
            "loan_id",
            unique=True,
            postgresql_where=text("status IN ('PENDING_APPROVAL', 'APPROVED')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    loan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loans.id"), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    initiated_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    initiated_on: Mapped[dt.date] = mapped_column(Date, nullable=False)
    decided_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    decided_on: Mapped[dt.date | None] = mapped_column(Date)
    decision_reason: Mapped[str | None] = mapped_column(Text)
    notice_sent_on: Mapped[dt.date | None] = mapped_column(Date)
    notice_method: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[dt.datetime] = _now()


class LoanBrief(Base):
    """Cached AG-03 briefs, one per loan and facts payload (FR-210)."""

    __tablename__ = "loan_briefs"
    __table_args__ = (UniqueConstraint("loan_id", "facts_hash", name="loan_briefs_one_per_facts"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    loan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loans.id"), nullable=False)
    facts_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    as_of: Mapped[dt.date] = mapped_column(Date, nullable=False)
    points: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    dropped: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    model_id: Mapped[str] = mapped_column(String, nullable=False)
    model_version: Mapped[str] = mapped_column(String, nullable=False)
    prompt_version: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[dt.datetime] = _now()


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint("actor_type IN ('USER', 'AGENT', 'SYSTEM')", name="audit_actor_type"),
        Index("audit_events_loan", "loan_id"),
        Index("audit_events_intake", "intake_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    occurred_at: Mapped[dt.datetime] = _now()
    actor_type: Mapped[str] = mapped_column(String, nullable=False)
    actor_id: Mapped[str] = mapped_column(String, nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)
    intake_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    loan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    entity: Mapped[str] = mapped_column(String, nullable=False)
    entity_id: Mapped[str] = mapped_column(String, nullable=False)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    model_id: Mapped[str | None] = mapped_column(String)
    model_version: Mapped[str | None] = mapped_column(String)
    prompt_version: Mapped[str | None] = mapped_column(String)
    request_id: Mapped[str | None] = mapped_column(String)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    method: Mapped[str] = mapped_column(String, nullable=False)
    path: Mapped[str] = mapped_column(String, nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[Any] = mapped_column(JSONB)
    created_at: Mapped[dt.datetime] = _now()


class SystemSettings(Base):
    __tablename__ = "system_settings"
    __table_args__ = (CheckConstraint("id = 1", name="system_settings_one_row"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    as_of_date: Mapped[dt.date | None] = mapped_column(Date)
    updated_by: Mapped[str | None] = mapped_column(String)
    updated_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class Alert(Base):
    """One alert per (rule, loan, anchor), ever (BR-303)."""

    __tablename__ = "alerts"
    __table_args__ = (
        UniqueConstraint("rule", "loan_id", "anchor", name="alerts_one_per_key"),
        CheckConstraint(_in("status", ALERT_STATUSES), name="alerts_status_allowed"),
        CheckConstraint(_in("severity", SEVERITIES), name="alerts_severity_allowed"),
        CheckConstraint(_in("owner_role", ROLES), name="alerts_owner_allowed"),
        Index("alerts_owner_status", "owner_role", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    loan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loans.id"), nullable=False)
    rule: Mapped[str] = mapped_column(String, nullable=False)
    anchor: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    owner_role: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="OPEN")
    due_on: Mapped[dt.date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    figures: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    opened_on: Mapped[dt.date] = mapped_column(Date, nullable=False)
    closed_on: Mapped[dt.date | None] = mapped_column(Date)
    snoozed_until: Mapped[dt.date | None] = mapped_column(Date)
    status_reason: Mapped[str | None] = mapped_column(Text)
    actioned_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    outreach_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    communication_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[dt.datetime] = _now()
    updated_at: Mapped[dt.datetime] = _now()


class Communication(Base):
    """An email sent or a call logged (FR-308)."""

    __tablename__ = "communications"
    __table_args__ = (
        CheckConstraint(_in("channel", CHANNELS), name="communications_channel_allowed"),
        CheckConstraint(
            "outcome IS NULL OR " + _in("outcome", CALL_OUTCOMES),
            name="communications_outcome_allowed",
        ),
        CheckConstraint(
            "outcome IS DISTINCT FROM 'PROMISE_TO_PAY' "
            "OR (promise_date IS NOT NULL AND promise_amount > 0)",
            name="communications_promise_complete",
        ),
        CheckConstraint(
            "to_address IS NULL OR to_address LIKE '%.example'",
            name="communications_to_synthetic",
        ),
        Index("communications_loan", "loan_id", "occurred_on"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    loan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loans.id"), nullable=False)
    channel: Mapped[str] = mapped_column(String, nullable=False)
    occurred_on: Mapped[dt.date] = mapped_column(Date, nullable=False)
    by_user: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    contact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contacts.id"))
    to_address: Mapped[str | None] = mapped_column(String)
    cc: Mapped[str | None] = mapped_column(String)
    subject: Mapped[str | None] = mapped_column(Text)
    body: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)
    promise_date: Mapped[dt.date | None] = mapped_column(Date)
    promise_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    alert_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("alerts.id"))
    message_id: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[dt.datetime] = _now()


class Outreach(Base):
    """An AG-04 draft and, once sent, its link to the communication (US-16, BR-305)."""

    __tablename__ = "outreach"
    __table_args__ = (
        CheckConstraint(_in("status", OUTREACH_STATUSES), name="outreach_status_allowed"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    loan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loans.id"), nullable=False)
    alert_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("alerts.id"))
    contact_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("contacts.id"), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="DRAFT")
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    facts: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    confirmed: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    model_id: Mapped[str] = mapped_column(String, nullable=False)
    model_version: Mapped[str] = mapped_column(String, nullable=False)
    prompt_version: Mapped[str] = mapped_column(String, nullable=False)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[dt.datetime] = _now()
    sent_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    communication_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("communications.id"))
