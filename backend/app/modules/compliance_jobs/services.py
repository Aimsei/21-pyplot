"""Services de conformité RGPD/CSE, maintenance périodique et diagnostics anonymisés."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.modules.compliance_jobs import repositories
from app.modules.compliance_jobs.schemas import (
    DepartmentFlowOut,
    DiagnosticsOut,
    MaintenanceReportOut,
    PurgeReportOut,
)
from app.modules.connectors.services import get_inbound_connectors_status
from app.modules.embeddings_client.services import EmbeddingsPort

logger = logging.getLogger(__name__)


async def run_gdpr_purge(
    session: AsyncSession, runtime_config: RuntimeConfig, *, now: datetime | None = None
) -> PurgeReportOut:
    """Purge glissante des identifiants nominatifs dans `solicitations` (> TTL runtime)."""
    ref_now = now or datetime.now(UTC)
    ttl_days = runtime_config.compliance.solicitation_nominative_ttl_days
    count, cutoff = await repositories.purge_nominative_solicitations(
        session, ttl_days=ttl_days, now=ref_now
    )
    await session.commit()
    logger.info(
        "Purge RGPD/CSE exécutée",
        extra={"structured": {"ttl_days": ttl_days, "anonymized_count": count}},
    )
    return PurgeReportOut(
        ttl_days=ttl_days,
        cutoff_utc=cutoff,
        anonymized_solicitations_count=count,
        executed_at=ref_now,
    )


async def run_maintenance_jobs(
    session: AsyncSession, *, now: datetime | None = None
) -> MaintenanceReportOut:
    """Réinitialise les modes Focus expirés, marque les questions échues et agrège les flux."""
    ref_now = now or datetime.now(UTC)
    focus_reset = await repositories.reset_expired_focus_modes(session, now=ref_now)
    q_expired = await repositories.mark_expired_temporary_questions(session, now=ref_now)
    flows = await repositories.rebuild_department_flow_aggregates(session, now=ref_now)
    await session.commit()
    logger.info(
        "Maintenance périodique exécutée",
        extra={
            "structured": {
                "focus_reset": focus_reset,
                "questions_expired": q_expired,
                "flows_upserted": flows,
            }
        },
    )
    return MaintenanceReportOut(
        expired_focus_users_reset=focus_reset,
        expired_questions_marked=q_expired,
        flow_aggregates_upserted=flows,
        executed_at=ref_now,
    )


async def get_system_diagnostics(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    runtime_config: RuntimeConfig,
) -> DiagnosticsOut:
    """Collecte l'état système et les flux agrégés anonymisés (zéro classement individuel)."""
    now = datetime.now(UTC)
    pgvec = await repositories.check_pgvector_enabled(session)
    totals, pending_purge, anonymized = await repositories.collect_totals(
        session,
        ttl_days=runtime_config.compliance.solicitation_nominative_ttl_days,
        now=now,
    )
    flow_rows = await repositories.list_recent_department_flows(session)
    if not flow_rows and totals.get("solicitations_total", 0) > 0:
        await repositories.rebuild_department_flow_aggregates(session, now=now)
        await session.commit()
        flow_rows = await repositories.list_recent_department_flows(session)
    flows = [
        DepartmentFlowOut(
            period_week=agg.period_week,
            source_department_name=src_name,
            target_department_name=tgt_name,
            skill_name=skill_name,
            solicitation_count=agg.solicitation_count,
            resolved_count=agg.resolved_count,
            rerouted_count=agg.rerouted_count,
        )
        for agg, src_name, tgt_name, skill_name in flow_rows
    ]

    emb_health = None
    emb_err: str | None = None
    try:
        emb_health = await embeddings.health()
    except Exception as exc:
        emb_err = str(exc)

    return DiagnosticsOut(
        db_status="ok",
        pgvector_enabled=pgvec,
        embeddings=emb_health,
        embeddings_error=emb_err,
        totals=totals,
        solicitations_pending_purge=pending_purge,
        solicitations_anonymized=anonymized,
        inbound_connectors=get_inbound_connectors_status(runtime_config),
        recent_department_flows=flows,
        individual_rankings_exposed=False,
    )
