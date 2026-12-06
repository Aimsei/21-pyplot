"""Add last_focus_ended_at column on users for Focus mode cooldown.

Revision ID: 0003_user_focus_cooldown
Revises: 0002_questions_acl
Create Date: 2026-12-06
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_user_focus_cooldown"
down_revision: str | None = "0002_questions_acl"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("last_focus_ended_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "last_focus_ended_at")
