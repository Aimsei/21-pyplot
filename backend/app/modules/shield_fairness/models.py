"""Modèles ORM du domaine shield_fairness (sollicitations et purge RGPD 30j)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class Solicitation(UUIDPrimaryKeyMixin, Base):
    """Trace d'une mise en relation.

    Les colonnes nominatives `requester_id` et `target_user_id` sont mises à NULL
    par la tâche de purge RGPD/CSE au-delà du TTL configuré dans `runtime.yaml` (30j),
    tout en conservant les départements pour le graphe anonymisé (Phase 3).
    """

    __tablename__ = "solicitations"
    __table_args__ = (
        CheckConstraint(
            "urgency_level IN ('normal', 'high', 'critical')",
            name="solicitations_urgency_valid",
        ),
        CheckConstraint(
            "channel IN ('copy', 'mailto', 'teams', 'slack', 'mattermost', 'tchap')",
            name="solicitations_channel_valid",
        ),
        CheckConstraint(
            "status IN ('sent', 'rerouted', 'resolved', 'unresolved', 'unknown')",
            name="solicitations_status_valid",
        ),
    )

    question_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id", ondelete="SET NULL"), nullable=True
    )
    # Identifiants nominatifs purgés (mis à NULL) après TTL RGPD/CSE
    requester_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Métadonnées structurelles anonymisées conservées pour l'analyse de flux Phase 3
    requester_department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    target_department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    primary_skill_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="SET NULL"), nullable=True
    )
    urgency_level: Mapped[str] = mapped_column(String(16), nullable=False, default="normal")
    urgency_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    channel: Mapped[str] = mapped_column(String(24), nullable=False, default="copy")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="sent")
    was_useful: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    anonymized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
