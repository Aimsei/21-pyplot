"""Modèles SQLAlchemy du domaine identity_org (organisation, utilisateurs, groupes ACL)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin, utc_now


class Department(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "departments"

    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    parent_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    site_location: Mapped[str | None] = mapped_column(String(120), nullable=True)

    users: Mapped[list[User]] = relationship(back_populates="department")


class SecurityGroup(UUIDMixin, TimestampMixin, Base):
    """Groupe de sécurité ACL utilisé pour le pre-filtering (ex: GRP_PROG_HELIOS)."""

    __tablename__ = "security_groups"

    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class JobProfile(UUIDMixin, TimestampMixin, Base):
    """Fiche de poste (job description) avec embedding pour le matching."""

    __tablename__ = "job_profiles"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    responsibilities: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    embedding = mapped_column(Vector(384), nullable=True)  # Vector(dim) en migration
    tsv: Mapped[str | None] = mapped_column(nullable=True)  # TSVECTOR en migration


class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"

    sso_subject: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, server_default="employee")
    hierarchy_level: Mapped[int] = mapped_column(Integer, nullable=False, server_default="2")
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=True
    )
    job_profile_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_profiles.id", ondelete="SET NULL"), nullable=True
    )
    availability_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="available"
    )
    focus_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    weekly_quota_max: Mapped[int] = mapped_column(Integer, nullable=False, server_default="10")
    is_volunteer_reviewer: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    departure_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    department: Mapped[Department | None] = relationship(back_populates="users")
    group_memberships: Mapped[list[UserSecurityGroup]] = relationship(back_populates="user")


class UserSecurityGroup(Base):
    """Table de liaison many-to-many users <-> security_groups."""

    __tablename__ = "user_security_groups"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("security_groups.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="group_memberships")
