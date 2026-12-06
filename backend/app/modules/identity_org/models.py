"""Modèles ORM du domaine identity_org (organisation, départements, postes, utilisateurs)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class OrganizationConfigAudit(UUIDPrimaryKeyMixin, Base):
    """Journal non sensible des configurations runtime validées au démarrage."""

    __tablename__ = "organization_config"

    config_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    organization_name: Mapped[str] = mapped_column(String(200), nullable=False)
    build_version: Mapped[str] = mapped_column(String(40), nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(200), nullable=False)
    embedding_dimension: Mapped[int] = mapped_column(Integer, nullable=False)
    config_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    loaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Department(UUIDPrimaryKeyMixin, Base):
    """Département / direction de l'organisation."""

    __tablename__ = "departments"

    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    parent_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    site_location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class JobDescription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Fiche de poste gérée par les managers, vectorisée pour le matching."""

    __tablename__ = "job_descriptions"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    responsibilities: Mapped[str] = mapped_column(Text, nullable=False, default="")
    embedding: Mapped[list[float] | None] = mapped_column(Vector(), nullable=True)
    tsv: Mapped[Any] = mapped_column(TSVECTOR, nullable=True)


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Collaborateur authentifié via SSO OIDC ou sélecteur dev local."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('intern', 'employee', 'expert', 'manager', 'director', 'admin')",
            name="users_role_valid",
        ),
        CheckConstraint(
            "hierarchy_level >= 1 AND hierarchy_level <= 6",
            name="users_hierarchy_level_range",
        ),
        CheckConstraint(
            "availability_status IN ('open', 'urgent_only', 'focus')",
            name="users_availability_status_valid",
        ),
        CheckConstraint(
            "weekly_quota_max >= 1 AND weekly_quota_max <= 50",
            name="users_weekly_quota_range",
        ),
        CheckConstraint(
            "availability_status <> 'focus' OR focus_until IS NOT NULL",
            name="users_focus_requires_end_date",
        ),
    )

    sso_subject: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="employee")
    hierarchy_level: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    manager_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    job_description_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True
    )
    availability_status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    focus_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_focus_ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    weekly_quota_max: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    is_volunteer_reviewer: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    departure_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
