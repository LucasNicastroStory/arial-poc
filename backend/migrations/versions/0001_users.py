"""Baseline: users table (data-model.md users; users.role and users.email constraints).

Revision ID: 0001_users
Revises:
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_users"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False, unique=True),
        sa.Column("phone", sa.String(), nullable=True),
        sa.CheckConstraint(
            "role IN ('ops_analyst', 'rm', 'collections', 'credit_officer', 'auditor')",
            name="users_role_allowed",
        ),
        sa.CheckConstraint("email LIKE '%.example'", name="users_email_synthetic"),
    )


def downgrade() -> None:
    op.drop_table("users")
