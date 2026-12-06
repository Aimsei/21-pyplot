"""Modèles ORM du domaine questions_rerouting (questions, votes, redirections)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Question(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Question posée en langage naturel, temporalité et compte-rendu libre."""

    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'resolved', 'unresolved', 'unknown')",
            name="questions_status_valid",
        ),
        CheckConstraint(
            "visibility IN ('public', 'restricted')",
            name="ck_questions_visibility_valid",
        ),
        CheckConstraint(
            "visibility = 'public' OR cardinality(allowed_group_ids) > 0",
            name="ck_questions_restricted_requires_groups",
        ),
    )

    author_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(), nullable=True)
    tsv: Mapped[Any] = mapped_column(TSVECTOR, nullable=True)

    initial_referent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    final_referent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")

    # Compte-rendu optionnel en format libre (rempli uniquement par le demandeur)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_links: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    resolution_attachment_ref: Mapped[str | None] = mapped_column(String(500), nullable=True)

    is_temporary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_expired: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    visibility: Mapped[str] = mapped_column(String(24), nullable=False, default="public")
    allowed_group_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False, default=list
    )
    is_private_ephemeral: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    usefulness_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class QuestionVote(Base):
    """Vote d'utilité idempotent par utilisateur sur une question passée."""

    __tablename__ = "question_votes"

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    is_useful: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class QuestionReroute(UUIDPrimaryKeyMixin, Base):
    """Saut de redirection dans une chaîne de rerouting (A -> B -> C)."""

    __tablename__ = "question_reroutes"
    __table_args__ = (
        CheckConstraint("from_user_id <> to_user_id", name="question_reroutes_distinct_users"),
        CheckConstraint("step_order >= 1", name="question_reroutes_step_positive"),
    )

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    to_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    redirected_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
