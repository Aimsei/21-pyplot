"""Modèles ORM du domaine initiatives (projets, idées, paternité, fusions).

Invariant vectoriel : `public_embedding` et `private_embedding` sont strictement
séparées et ne doivent JAMAIS apparaître dans une même requête SQL.
Un projet `restricted` a obligatoirement `public_embedding IS NULL` et `public_tsv IS NULL`.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Initiative(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Projet ou idée avec cloisonnement à 3 niveaux et double vectorisation."""

    __tablename__ = "initiatives"
    __table_args__ = (
        CheckConstraint(
            "visibility IN ('public', 'summary_only', 'restricted')",
            name="initiatives_visibility_valid",
        ),
        CheckConstraint(
            "status IN ('idea', 'pending_validation', 'scoping', 'in_progress', 'deployed', 'archived')",
            name="initiatives_status_valid",
        ),
        CheckConstraint(
            "status <> 'archived' OR (archive_reason IS NOT NULL AND length(trim(archive_reason)) > 0)",
            name="initiatives_archive_reason_required",
        ),
        CheckConstraint(
            "visibility = 'public' OR cardinality(allowed_group_ids) > 0",
            name="initiatives_restricted_requires_groups",
        ),
        CheckConstraint(
            "visibility <> 'restricted' OR (public_embedding IS NULL AND public_tsv IS NULL)",
            name="initiatives_restricted_no_public_index",
        ),
    )

    title: Mapped[str] = mapped_column(String(220), nullable=False)
    public_summary: Mapped[str] = mapped_column(Text, nullable=False)
    full_description: Mapped[str | None] = mapped_column(Text, nullable=True)

    public_embedding: Mapped[list[float] | None] = mapped_column(Vector(), nullable=True)
    private_embedding: Mapped[list[float] | None] = mapped_column(Vector(), nullable=True)
    public_tsv: Mapped[Any] = mapped_column(TSVECTOR, nullable=True)
    private_tsv: Mapped[Any] = mapped_column(TSVECTOR, nullable=True)

    visibility: Mapped[str] = mapped_column(String(24), nullable=False, default="public")
    allowed_group_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False, default=list
    )
    status: Mapped[str] = mapped_column(String(28), nullable=False, default="idea")
    archive_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    # Paternité inaltérable (verrouillée aussi par trigger PostgreSQL BEFORE UPDATE)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )

    validated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    validation_comment: Mapped[str | None] = mapped_column(Text, nullable=True)


class InitiativeMember(UUIDPrimaryKeyMixin, Base):
    """Membres d'une initiative — conserve `initiator` et `co_initiator` après fusion."""

    __tablename__ = "initiative_members"
    __table_args__ = (
        UniqueConstraint("initiative_id", "user_id", "role", name="uq_init_member_role"),
        CheckConstraint(
            "role IN ('initiator', 'co_initiator', 'lead', 'contributor', 'reviewer')",
            name="initiative_members_role_valid",
        ),
    )

    initiative_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("initiatives.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False, default="contributor")
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class InitiativeSkill(Base):
    """Association initiative ↔ compétence."""

    __tablename__ = "initiative_skills"

    initiative_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("initiatives.id", ondelete="CASCADE"), primary_key=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True
    )


class InitiativeLink(UUIDPrimaryKeyMixin, Base):
    """Traçabilité des fusions d'idées, doublons détectés et synergies."""

    __tablename__ = "initiative_links"
    __table_args__ = (
        CheckConstraint(
            "link_type IN ('merged_into', 'duplicate_of', 'synergy_with', 'supersedes')",
            name="initiative_links_type_valid",
        ),
        CheckConstraint(
            "source_initiative_id <> target_initiative_id",
            name="initiative_links_no_self",
        ),
    )

    source_initiative_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("initiatives.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_initiative_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("initiatives.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    link_type: Mapped[str] = mapped_column(String(24), nullable=False)
    similarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
