"""F1 tables: intakes, documents, extracted fields, flags, loans, contacts, audit events,
idempotency keys and system settings (specs/002-doc-intake-activation/data-model.md).

The audit table is insert-only: a trigger rejects UPDATE and DELETE (FR-901, Constitution IV).

Revision ID: 0002_intake
Revises: 0001_users
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002_intake"
down_revision = "0001_users"
branch_labels = None
depends_on = None


AUDIT_GUARD_FUNCTION = """
CREATE FUNCTION audit_events_reject_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit_events is append-only: % is not allowed', TG_OP;
END;
$$
"""
AUDIT_GUARD_TRIGGER = """
CREATE TRIGGER audit_events_insert_only
BEFORE UPDATE OR DELETE ON audit_events
FOR EACH ROW EXECUTE FUNCTION audit_events_reject_change()
"""


def upgrade() -> None:
    op.create_table(
        "audit_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("actor_type", sa.String(), nullable=False),
        sa.Column("actor_id", sa.String(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("intake_id", sa.Uuid(), nullable=True),
        sa.Column("loan_id", sa.Uuid(), nullable=True),
        sa.Column("entity", sa.String(), nullable=False),
        sa.Column("entity_id", sa.String(), nullable=False),
        sa.Column("before", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("after", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("model_id", sa.String(), nullable=True),
        sa.Column("model_version", sa.String(), nullable=True),
        sa.Column("prompt_version", sa.String(), nullable=True),
        sa.Column("request_id", sa.String(), nullable=True),
        sa.CheckConstraint("actor_type IN ('USER', 'AGENT', 'SYSTEM')", name="audit_actor_type"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("audit_events_intake", "audit_events", ["intake_id"], unique=False)
    op.create_index("audit_events_loan", "audit_events", ["loan_id"], unique=False)
    op.create_table(
        "idempotency_keys",
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("key", sa.String(length=200), nullable=False),
        sa.Column("method", sa.String(), nullable=False),
        sa.Column("path", sa.String(), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("response_body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("user_id", "key"),
    )
    op.create_table(
        "intakes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("queue_key", sa.String(), nullable=True),
        sa.Column("created_by", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("loan_id", sa.Uuid(), nullable=True),
        sa.Column("declined_by", sa.String(), nullable=True),
        sa.Column("declined_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decline_reason", sa.Text(), nullable=True),
        sa.Column("completeness", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.CheckConstraint(
            "status IN ('UPLOADED', 'CLASSIFYING', 'CLASSIFICATION_REVIEW', 'INCOMPLETE', 'EXTRACTING', 'DATA_REVIEW', 'ACTIVE', 'DECLINED')",
            name="intakes_status_allowed",
        ),
        sa.CheckConstraint(
            "(declined_at IS NULL) = (decline_reason IS NULL) AND (decline_reason IS NULL OR length(decline_reason) >= 3)",
            name="intakes_decline_reason",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "intakes_one_live_per_package",
        "intakes",
        ["queue_key"],
        unique=True,
        postgresql_where=sa.text("queue_key IS NOT NULL AND status <> 'DECLINED'"),
    )
    op.create_table(
        "system_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=True),
        sa.Column("updated_by", sa.String(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("id = 1", name="system_settings_one_row"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("intake_id", sa.Uuid(), nullable=False),
        sa.Column("loan_id", sa.Uuid(), nullable=True),
        sa.Column("filename", sa.String(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("doc_type", sa.String(), nullable=True),
        sa.Column("doc_type_confidence", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("doc_type_confirmed_by", sa.String(), nullable=True),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("late_arrival", sa.Boolean(), nullable=False),
        sa.Column("added_by", sa.String(), nullable=False),
        sa.Column(
            "added_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint(
            "doc_type IS NULL OR doc_type IN ('PROMISSORY_NOTE', 'LOAN_AGREEMENT', 'LOAN_APPLICATION', 'GUARANTY', 'SECURITY_AGREEMENT', 'INSURANCE_CERTIFICATE', 'CLOSING_STATEMENT', 'OTHER')",
            name="documents_doc_type_allowed",
        ),
        sa.CheckConstraint(
            "state IN ('PENDING', 'CLASSIFIED', 'EXTRACTED', 'SKIPPED', 'FAILED')",
            name="documents_state_allowed",
        ),
        sa.CheckConstraint(
            "doc_type_confidence IS NULL OR doc_type_confidence BETWEEN 0 AND 1",
            name="documents_confidence_range",
        ),
        sa.CheckConstraint("length(sha256) = 64", name="documents_sha256_length"),
        sa.CheckConstraint("size_bytes BETWEEN 1 AND 26214400", name="documents_size_allowed"),
        sa.ForeignKeyConstraint(
            ["intake_id"],
            ["intakes.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("intake_id", "sha256", name="documents_unique_file_per_intake"),
    )
    op.create_table(
        "loans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("loan_number", sa.String(), nullable=False),
        sa.Column("borrower_legal_name", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("principal", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("annual_rate", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("terms", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("agreement", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rm_user_id", sa.String(), nullable=True),
        sa.Column("funding_date", sa.Date(), nullable=True),
        sa.Column("ledger_linked", sa.Boolean(), nullable=False),
        sa.Column("intake_id", sa.Uuid(), nullable=False),
        sa.Column("activated_by", sa.String(), nullable=False),
        sa.Column(
            "activated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("stage_evaluation", sa.String(), nullable=False),
        sa.CheckConstraint(
            "stage_evaluation IN ('PENDING')", name="loans_stage_evaluation_allowed"
        ),
        sa.CheckConstraint("status IN ('ACTIVE')", name="loans_status_allowed"),
        sa.CheckConstraint("principal > 0", name="loans_principal_positive"),
        sa.ForeignKeyConstraint(
            ["intake_id"],
            ["intakes.id"],
        ),
        sa.ForeignKeyConstraint(
            ["rm_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("intake_id"),
        sa.UniqueConstraint("loan_number"),
    )
    op.create_table(
        "contacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("loan_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("organisation", sa.String(), nullable=True),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("phone", sa.String(), nullable=True),
        sa.Column("address", sa.String(), nullable=True),
        sa.Column("source_field_ids", postgresql.ARRAY(sa.Uuid()), nullable=False),
        sa.CheckConstraint(
            "role IN ('BORROWER_PRIMARY', 'BORROWER_SECONDARY', 'SIGNER', 'GUARANTOR', 'NOTICE_BORROWER', 'NOTICE_LENDER', 'INSURANCE_AGENT', 'BANK_RM')",
            name="contacts_role_allowed",
        ),
        sa.ForeignKeyConstraint(
            ["loan_id"],
            ["loans.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "extracted_fields",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("intake_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("doc_type", sa.String(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("label", sa.String(), nullable=False),
        sa.Column("value_type", sa.String(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("original_value", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("source_text", sa.Text(), nullable=False),
        sa.Column("source_found", sa.Boolean(), nullable=False),
        sa.Column("highlight", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("corrected_by", sa.String(), nullable=True),
        sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "value_type IN ('text', 'date', 'money', 'pct', 'int', 'bool')",
            name="extracted_fields_type_allowed",
        ),
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="extracted_fields_confidence_range"),
        sa.CheckConstraint("page >= 1", name="extracted_fields_page_positive"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
        ),
        sa.ForeignKeyConstraint(
            ["intake_id"],
            ["intakes.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "key", name="extracted_fields_one_per_key"),
    )
    op.create_table(
        "flags",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("intake_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("rule", sa.String(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("primary_field_id", sa.Uuid(), nullable=True),
        sa.Column("related_field_ids", postgresql.ARRAY(sa.Uuid()), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("resolved_by", sa.String(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(status = 'OPEN') = (resolution IS NULL)", name="flags_resolution_matches_status"
        ),
        sa.CheckConstraint(
            "NOT (code = 'UNSUPPORTED' AND resolution IN ('CONFIRMED', 'ACCEPTED'))",
            name="flags_unsupported_not_accepted",
        ),
        sa.CheckConstraint(
            "code IN ('LOW_CONFIDENCE', 'SOURCE_NOT_FOUND', 'INVALID_VALUE', 'BORROWER_NAME_MISMATCH', 'AMOUNT_MISMATCH', 'INSTALLMENT_MISMATCH', 'MATURITY_MISMATCH', 'GUARANTOR_MISMATCH', 'INSURED_NAME_MISMATCH', 'TAX_ID_MISMATCH', 'UNSUPPORTED', 'LOW_CLASSIFICATION_CONFIDENCE', 'DUPLICATE_REQUIRED_TYPE')",
            name="flags_code_allowed",
        ),
        sa.CheckConstraint(
            "resolution <> 'ACCEPTED' OR length(reason) >= 3", name="flags_accept_needs_reason"
        ),
        sa.CheckConstraint(
            "resolution IS NULL OR resolution IN ('CONFIRMED', 'CORRECTED', 'ACCEPTED')",
            name="flags_resolution_allowed",
        ),
        sa.CheckConstraint("status IN ('OPEN', 'RESOLVED')", name="flags_status_allowed"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
        ),
        sa.ForeignKeyConstraint(
            ["intake_id"],
            ["intakes.id"],
        ),
        sa.ForeignKeyConstraint(
            ["primary_field_id"],
            ["extracted_fields.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.execute(AUDIT_GUARD_FUNCTION)
    op.execute(AUDIT_GUARD_TRIGGER)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS audit_events_insert_only ON audit_events")
    op.execute("DROP FUNCTION IF EXISTS audit_events_reject_change()")
    op.drop_table("flags")
    op.drop_table("extracted_fields")
    op.drop_table("contacts")
    op.drop_table("loans")
    op.drop_table("documents")
    op.drop_table("system_settings")
    op.drop_index(
        "intakes_one_live_per_package",
        table_name="intakes",
        postgresql_where=sa.text("queue_key IS NOT NULL AND status <> 'DECLINED'"),
    )
    op.drop_table("intakes")
    op.drop_table("idempotency_keys")
    op.drop_index("audit_events_loan", table_name="audit_events")
    op.drop_index("audit_events_intake", table_name="audit_events")
    op.drop_table("audit_events")
