"""Tâches de conformité RGPD/CSE — purge nominative, maintenance (APScheduler)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig


async def run_gdpr_purge(session: AsyncSession, rcfg: RuntimeConfig) -> dict[str, int]:
    """Anonymise les identifiants nominatifs des sollicitations au-delà du TTL (30j défaut)."""
    ttl_days = rcfg.compliance.solicitation_nominative_ttl_days
    cutoff = datetime.now(UTC) - timedelta(days=ttl_days)
    result = await session.execute(
        text("""
            UPDATE sollicitations
            SET from_user_id = NULL, anonymized_at = now()
            WHERE anonymized_at IS NULL AND created_at < :cutoff
        """),
        {"cutoff": cutoff},
    )
    rowcount = getattr(result, "rowcount", 0) or 0
    return {"purged": rowcount}


async def run_maintenance_jobs(session: AsyncSession) -> dict[str, int]:
    """Expirations : questions temporaires, modes Focus terminés."""
    now = datetime.now(UTC)
    q = await session.execute(
        text(
            "UPDATE questions SET status = 'expired' WHERE is_temporary AND expires_at < :now AND status <> 'expired'"
        ),
        {"now": now},
    )
    f = await session.execute(
        text("UPDATE users SET focus_until = NULL WHERE focus_until < :now"),
        {"now": now},
    )
    return {
        "questions_expired": getattr(q, "rowcount", 0) or 0,
        "focus_expired": getattr(f, "rowcount", 0) or 0,
    }


async def run_all_compliance_jobs(session: AsyncSession, rcfg: RuntimeConfig) -> None:
    """Point d'entrée pour le scheduler (APScheduler)."""
    await run_gdpr_purge(session, rcfg)
    await run_maintenance_jobs(session)
    await session.commit()
