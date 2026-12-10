"""F2 tables and columns: default cases (read-only until F4), the loan brief cache, and contact
edit tracking (specs/003-loan-360/data-model.md).

Revision ID: 0003_loan360
Revises: 0002_intake
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003_loan360"
down_revision = "0002_intake"
branch_labels = None
depends_on = None

LIVE = "status IN ('PENDING_APPROVAL', 'APPROVED')"


def upgrade() -> None:
    op.create_table(
        "default_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("loan_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("initiated_by", sa.String(), nullable=False),
        sa.Column("initiated_on", sa.Date(), nullable=False),
        sa.Column("decided_by", sa.String(), nullable=True),
        sa.Column("decided_on", sa.Date(), nullable=True),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("notice_sent_on", sa.Date(), nullable=True),
        sa.Column("notice_method", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('PENDING_APPROVAL', 'APPROVED', 'REJECTED', 'WITHDRAWN')",
            name="default_cases_status_allowed",
        ),
        sa.CheckConstraint("length(reason) >= 3", name="default_cases_reason_present"),
        sa.ForeignKeyConstraint(["decided_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["initiated_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["loan_id"], ["loans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "default_cases_one_live_per_loan",
        "default_cases",
        ["loan_id"],
        unique=True,
        postgresql_where=sa.text(LIVE),
    )
    op.create_table(
        "loan_briefs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("loan_id", sa.Uuid(), nullable=False),
        sa.Column("facts_hash", sa.String(length=64), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("points", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("dropped", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_id", sa.String(), nullable=False),
        sa.Column("model_version", sa.String(), nullable=False),
        sa.Column("prompt_version", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["loan_id"], ["loans.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("loan_id", "facts_hash", name="loan_briefs_one_per_facts"),
    )
    op.add_column(
        "contacts",
        sa.Column("origin", sa.String(), server_default="EXTRACTED", nullable=False),
    )
    op.add_column(
        "contacts", sa.Column("original", postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )
    op.add_column("contacts", sa.Column("updated_by", sa.String(), nullable=True))
    op.add_column("contacts", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key("contacts_updated_by_fkey", "contacts", "users", ["updated_by"], ["id"])
    op.create_check_constraint(
        "contacts_origin_allowed", "contacts", "origin IN ('EXTRACTED', 'USER')"
    )
    op.create_check_constraint(
        "contacts_email_synthetic", "contacts", "email IS NULL OR email LIKE '%.example'"
    )


def downgrade() -> None:
    op.drop_constraint("contacts_email_synthetic", "contacts", type_="check")
    op.drop_constraint("contacts_origin_allowed", "contacts", type_="check")
    op.drop_constraint("contacts_updated_by_fkey", "contacts", type_="foreignkey")
    op.drop_column("contacts", "updated_at")
    op.drop_column("contacts", "updated_by")
    op.drop_column("contacts", "original")
    op.drop_column("contacts", "origin")
    op.drop_table("loan_briefs")
    op.drop_index("default_cases_one_live_per_loan", table_name="default_cases")
    op.drop_table("default_cases")
