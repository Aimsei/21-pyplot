"""Add ACL visibility, allowed_group_ids and ephemeral privacy on questions.

Revision ID: 0002_questions_acl
Revises: 0001_initial_schema
Create Date: 2026-12-06
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_questions_acl"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "questions",
        sa.Column(
            "visibility",
            sa.String(length=24),
            nullable=False,
            server_default="public",
        ),
    )
    op.add_column(
        "questions",
        sa.Column(
            "allowed_group_ids",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
            server_default=sa.text("'{}'::uuid[]"),
        ),
    )
    op.add_column(
        "questions",
        sa.Column(
            "is_private_ephemeral",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.create_check_constraint(
        "ck_questions_visibility_valid",
        "questions",
        "visibility IN ('public', 'restricted')",
    )
    op.create_check_constraint(
        "ck_questions_restricted_requires_groups",
        "questions",
        "visibility = 'public' OR cardinality(allowed_group_ids) > 0",
    )
    op.create_index(
        "ix_questions_allowed_group_ids_gin",
        "questions",
        ["allowed_group_ids"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_questions_allowed_group_ids_gin", table_name="questions")
    op.drop_constraint("ck_questions_restricted_requires_groups", "questions", type_="check")
    op.drop_constraint("ck_questions_visibility_valid", "questions", type_="check")
    op.drop_column("questions", "is_private_ephemeral")
    op.drop_column("questions", "allowed_group_ids")
    op.drop_column("questions", "visibility")
