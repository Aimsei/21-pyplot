"""Modèles SQLAlchemy du domaine skills_profile (compétences)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDMixin, utc_now


class Skill(UUIDMixin, TimestampMixin, Base):
    """Compétence référencée (avec embedding vectoriel pour le matching sémantique)."""

    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, server_default="general")
    synonyms: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")
    embedding = mapped_column(Vector(384), nullable=True)  # Vector(dim) en migration
    tsv: Mapped[str | None] = mapped_column(nullable=True)  # TSVECTOR en migration


class UserSkill(UUIDMixin, Base):
    """Maîtrise d'une compétence par un utilisateur (validation 1-clic, masquage)."""

    __tablename__ = "user_skills"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False
    )
    proficiency_level: Mapped[int] = mapped_column(Integer, nullable=False, server_default="3")
    validation_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="pending"
    )  # pending | validated | masked
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_practiced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),)
