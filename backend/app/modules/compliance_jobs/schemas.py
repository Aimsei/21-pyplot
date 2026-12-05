"""Schémas Pydantic du domaine compliance_jobs (RGPD/CSE, maintenance, diagnostics)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel

from app.modules.connectors.schemas import InboundConnectorStatus
from app.modules.embeddings_client.schemas import EmbeddingsHealth


class PurgeReportOut(BaseModel):
    ttl_days: int
    cutoff_utc: datetime
    anonymized_solicitations_count: int
    executed_at: datetime


class MaintenanceReportOut(BaseModel):
    expired_focus_users_reset: int
    expired_questions_marked: int
    flow_aggregates_upserted: int
    executed_at: datetime


class DepartmentFlowOut(BaseModel):
    period_week: date
    source_department_name: str
    target_department_name: str
    skill_name: str | None = None
    solicitation_count: int
    resolved_count: int
    rerouted_count: int


class DiagnosticsOut(BaseModel):
    """Diagnostics globaux et anonymisés (JAMAIS de classement individuel — RGPD/CSE)."""

    db_status: str
    pgvector_enabled: bool
    embeddings: EmbeddingsHealth | None = None
    embeddings_error: str | None = None
    totals: dict[str, int]
    solicitations_pending_purge: int
    solicitations_anonymized: int
    inbound_connectors: list[InboundConnectorStatus]
    recent_department_flows: list[DepartmentFlowOut]
    individual_rankings_exposed: bool = False
