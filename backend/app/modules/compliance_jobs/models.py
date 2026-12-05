"""Modèles ORM du domaine compliance_jobs (agrégats anonymisés inter-départements)."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class DepartmentFlowAggregate(UUIDPrimaryKeyMixin, Base):
    """Flux hebdomadaire anonymisé entre départements (préparation graphe Phase 3)."""

    __tablename__ = "department_flow_aggregates"
    __table_args__ = (
        UniqueConstraint(
            "period_week",
            "source_department_id",
            "target_department_id",
            "skill_id",
            name="uq_dept_flow_week_pair_skill",
        ),
    )

    period_week: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    source_department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="CASCADE"), nullable=False
    )
    target_department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="SET NULL"), nullable=True
    )
    solicitation_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    resolved_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rerouted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
