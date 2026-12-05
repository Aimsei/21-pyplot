"""Modèles SQLAlchemy du domaine initiatives (projets/idéés avec ACL 3 niveaux).

Règle d'or : `public_embedding` et `private_embedding` ne sont JAMAIS dans la même
requête. Un projet `restricted` ne doit pas avoir de `public_embedding` (trigger BDD).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin, utc_now


class Initiative(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "initiatives"

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    public_summary: Mapped[str] = mapped_column(Text, nullable=False)
    full_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    visibility: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="public"
    )  # public | summary_only | restricted
    allowed_group_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False, server_default="[]"
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, server_default="idea")
    archive_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    validated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    # Double colonne d'embedding — JAMAIS dans la même requête (contrainte BDD)
    public_embedding = mapped_column(Vector(384), nullable=True)  # Vector(dim)
    private_embedding = mapped_column(Vector(384), nullable=True)  # Vector(dim)
    public_tsv: Mapped[str | None] = mapped_column(nullable=True)  # TSVECTOR
    private_tsv: Mapped[str | None] = mapped_column(nullable=True)  # TSVECTOR

    members: Mapped[list[InitiativeMember]] = relationship(
        back_populates="initiative", cascade="all, delete-orphan"
    )

    __table_args__ = (
        # Un projet restricted ne doit JAMAIS avoir d'embedding public (anti-fuite)
        CheckConstraint(
            "visibility <> 'restricted' OR public_embedding IS NULL",
            name="ck_no_public_embedding_on_restricted",
        ),
        # Un projet public ne doit pas avoir d'embedding privé
        CheckConstraint(
            "visibility <> 'public' OR private_embedding IS NULL",
            name="ck_no_private_embedding_on_public",
        ),
    )


class InitiativeMember(UUIDMixin, Base):
    __tablename__ = "initiative_members"

    initiative_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("initiatives.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    member_role: Mapped[str] = mapped_column(String(50), nullable=False, server_default="member")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    initiative: Mapped[Initiative] = relationship(back_populates="members")


class InitiativeSkill(UUIDMixin, Base):
    __tablename__ = "initiative_skills"

    initiative_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("initiatives.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class InitiativeLink(UUIDMixin, Base):
    """Lien de similarité (doublon/synergie) entre deux initiatives."""

    __tablename__ = "initiative_links"

    initiative_a_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("initiatives.id", ondelete="CASCADE"), nullable=False
    )
    initiative_b_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("initiatives.id", ondelete="CASCADE"), nullable=False
    )
    link_type: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="synergy"
    )  # duplicate | synergy
    similarity_score: Mapped[float] = mapped_column(nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
