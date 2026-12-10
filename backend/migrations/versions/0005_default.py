"""F4: default case evidence and notice link; generated documents need no intake; the
NOTICE_OF_DEFAULT document type (specs/005-default-management).

Revision ID: 0005_default
Revises: 0004_alerts
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005_default"
down_revision = "0004_alerts"
branch_labels = None
depends_on = None

OLD_TYPES = (
    "PROMISSORY_NOTE",
    "LOAN_AGREEMENT",
    "LOAN_APPLICATION",
    "GUARANTY",
    "SECURITY_AGREEMENT",
    "INSURANCE_CERTIFICATE",
    "CLOSING_STATEMENT",
    "OTHER",
)
NEW_TYPES = (*OLD_TYPES, "NOTICE_OF_DEFAULT")


def _types(values: tuple[str, ...]) -> str:
    return "doc_type IS NULL OR doc_type IN (" + ", ".join(repr(v) for v in values) + ")"


def upgrade() -> None:
    op.add_column(
        "default_cases",
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column("default_cases", sa.Column("notice_document_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "default_cases_notice_document_id_fkey",
        "default_cases",
        "documents",
        ["notice_document_id"],
        ["id"],
    )
    op.alter_column("documents", "intake_id", existing_type=sa.Uuid(), nullable=True)
    op.drop_constraint("documents_doc_type_allowed", "documents", type_="check")
    op.create_check_constraint("documents_doc_type_allowed", "documents", _types(NEW_TYPES))


def downgrade() -> None:
    op.execute("UPDATE default_cases SET notice_document_id = NULL")
    op.execute("DELETE FROM documents WHERE doc_type = 'NOTICE_OF_DEFAULT'")
    op.drop_constraint("documents_doc_type_allowed", "documents", type_="check")
    op.create_check_constraint("documents_doc_type_allowed", "documents", _types(OLD_TYPES))
    op.alter_column("documents", "intake_id", existing_type=sa.Uuid(), nullable=False)
    op.drop_constraint("default_cases_notice_document_id_fkey", "default_cases", type_="foreignkey")
    op.drop_column("default_cases", "notice_document_id")
    op.drop_column("default_cases", "evidence")
