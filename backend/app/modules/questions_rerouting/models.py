"""Modèles SQLAlchemy du domaine questions_rerouting."""

from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin, utc_now


class Question(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "questions"

    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="open"
    )  # open | resolved | expired
    is_temporary: Mapped[bool] = mapped_column(nullable=False, server_default="true")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    embedding = mapped_column(Vector(384), nullable=True)  # Vector(dim)
    tsv: Mapped[str | None] = mapped_column(nullable=True)  # TSVECTOR
    usefulness_score: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    final_referent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_links: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")
    resolution_attachment_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)

    rerouting_hops: Mapped[list[ReroutingHop]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="ReroutingHop.hop_order"
    )


class ReroutingHop(UUIDMixin, Base):
    __tablename__ = "rerouting_hops"

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    from_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    to_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    hop_order: Mapped[int] = mapped_column(Integer, nullable=False)
    feedback: Mapped[str | None] = mapped_column(String(32), nullable=True)  # positive | negative
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    question: Mapped[Question] = relationship(back_populates="rerouting_hops")
