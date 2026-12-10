"""F3 tables: alerts, communications and outreach drafts, and loans.activated_on
(specs/004-alerts-outreach/plan.md).

Revision ID: 0004_alerts
Revises: 0003_loan360
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004_alerts"
down_revision = "0003_loan360"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "alerts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("loan_id", sa.Uuid(), nullable=False),
        sa.Column("rule", sa.String(), nullable=False),
        sa.Column("anchor", sa.String(), nullable=False),
        sa.Column("severity", sa.String(), nullable=False),
        sa.Column("owner_role", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("due_on", sa.Date(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("figures", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("opened_on", sa.Date(), nullable=False),
        sa.Column("closed_on", sa.Date(), nullable=True),
        sa.Column("snoozed_until", sa.Date(), nullable=True),
        sa.Column("status_reason", sa.Text(), nullable=True),
        sa.Column("actioned_by", sa.String(), nullable=True),
        sa.Column("outreach_id", sa.Uuid(), nullable=True),
        sa.Column("communication_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "owner_role IN ('ops_analyst', 'rm', 'collections', 'credit_officer', 'auditor')",
            name="alerts_owner_allowed",
        ),
        sa.CheckConstraint(
            "severity IN ('INFO', 'WARNING', 'HIGH', 'CRITICAL')", name="alerts_severity_allowed"
        ),
        sa.CheckConstraint(
            "status IN ('OPEN', 'SNOOZED', 'ACTIONED', 'DISMISSED', 'SUPERSEDED', 'RESOLVED')",
            name="alerts_status_allowed",
        ),
        sa.ForeignKeyConstraint(
            ["actioned_by"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["loan_id"],
            ["loans.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rule", "loan_id", "anchor", name="alerts_one_per_key"),
    )
    op.create_index("alerts_owner_status", "alerts", ["owner_role", "status"], unique=False)
    op.create_table(
        "communications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("loan_id", sa.Uuid(), nullable=False),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("occurred_on", sa.Date(), nullable=False),
        sa.Column("by_user", sa.String(), nullable=False),
        sa.Column("contact_id", sa.Uuid(), nullable=True),
        sa.Column("to_address", sa.String(), nullable=True),
        sa.Column("cc", sa.String(), nullable=True),
        sa.Column("subject", sa.Text(), nullable=True),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("outcome", sa.String(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("promise_date", sa.Date(), nullable=True),
        sa.Column("promise_amount", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("alert_id", sa.Uuid(), nullable=True),
        sa.Column("message_id", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("channel IN ('EMAIL', 'CALL')", name="communications_channel_allowed"),
        sa.CheckConstraint(
            "outcome IS DISTINCT FROM 'PROMISE_TO_PAY' OR (promise_date IS NOT NULL AND promise_amount > 0)",
            name="communications_promise_complete",
        ),
        sa.CheckConstraint(
            "outcome IS NULL OR outcome IN ('REACHED', 'LEFT_VOICEMAIL', 'NO_ANSWER', 'PROMISE_TO_PAY', 'DISPUTE')",
            name="communications_outcome_allowed",
        ),
        sa.CheckConstraint(
            "to_address IS NULL OR to_address LIKE '%.example'", name="communications_to_synthetic"
        ),
        sa.ForeignKeyConstraint(
            ["alert_id"],
            ["alerts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["by_user"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["contact_id"],
            ["contacts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["loan_id"],
            ["loans.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "communications_loan", "communications", ["loan_id", "occurred_on"], unique=False
    )
    op.create_table(
        "outreach",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("loan_id", sa.Uuid(), nullable=False),
        sa.Column("alert_id", sa.Uuid(), nullable=True),
        sa.Column("contact_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("facts", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("confirmed", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_id", sa.String(), nullable=False),
        sa.Column("model_version", sa.String(), nullable=False),
        sa.Column("prompt_version", sa.String(), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("communication_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint("status IN ('DRAFT', 'SENT')", name="outreach_status_allowed"),
        sa.ForeignKeyConstraint(
            ["alert_id"],
            ["alerts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["communication_id"],
            ["communications.id"],
        ),
        sa.ForeignKeyConstraint(
            ["contact_id"],
            ["contacts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["loan_id"],
            ["loans.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.add_column("loans", sa.Column("activated_on", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("loans", "activated_on")
    op.drop_table("outreach")
    op.drop_index("communications_loan", table_name="communications")
    op.drop_table("communications")
    op.drop_index("alerts_owner_status", table_name="alerts")
    op.drop_table("alerts")
