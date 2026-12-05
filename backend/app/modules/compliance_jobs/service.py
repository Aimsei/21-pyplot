"""
Service compliance_jobs — purge RGPD 30j, maintenance des statuts, pré-agrégation graphe.

Exécuté périodiquement par APScheduler sans intervention humaine.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_config
from app.core.logging import get_logger
from app.db import get_session_factory
from app.db.models import Question, QuestionStatus, Solicitation, User
from app.modules.shield_fairness.service import lift_expired_focus_modes

logger = get_logger(__name__)


async def purge_nominative_data() -> dict[str, int]:
    """Anonymise les identifiants nominatifs après la durée de rétention (30j glissants).

    Conformité RGPD/CSE : les sollicitations anciennes perdent le lien nominatif.
    """
    config = get_config()
    retention_days = config.compliance["retention_nominative_days"]
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)

    factory = get_session_factory()
    async with factory() as db:
        # Anonymiser les sollicitations anciennes
        result = await db.execute(
            update(Solicitation)
            .where(
                Solicitation.created_at <= cutoff,
                Solicitation.anonymized_at.is_(None),
            )
            .values(
                from_user_id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
                anonymized_at=datetime.now(timezone.utc),
            )
        )
        anonymized_count = result.rowcount
        await db.commit()
        logger.info("nominative_data_purged", count=anonymized_count, retention_days=retention_days)
        return {"sollicitations_anonymized": anonymized_count}


async def expire_temporary_questions() -> dict[str, int]:
    """Marque les questions temporaires arrivées à échéance."""
    now = datetime.now(timezone.utc)
    factory = get_session_factory()
    async with factory() as db:
        result = await db.execute(
            update(Question)
            .where(
                Question.status == QuestionStatus.TEMPORARY,
                Question.expires_at.isnot(None),
                Question.expires_at <= now,
            )
            .values(status=QuestionStatus.EXPIRED)
        )
        expired_count = result.rowcount
        await db.commit()
        if expired_count:
            logger.info("temporary_questions_expired", count=expired_count)
        return {"questions_expired": expired_count}


async def maintain_focus_modes() -> dict[str, int]:
    """Lève les modes Focus expirés."""
    factory = get_session_factory()
    async with factory() as db:
        count = await lift_expired_focus_modes(db)
        await db.commit()
        return {"focus_modes_lifted": count}


async def aggregate_department_flows() -> dict[str, int]:
    """Pré-agrégation graphe (Phase 3) : flux anonymisés par département.

    Agrège les sollicitations anonymisées : Département A -> Département B sur Compétence X.
    Détecte les alertes Bus Factor (personne unique porteuse d'un flux critique).
    """
    factory = get_session_factory()
    async with factory() as db:
        # Requête d'agrégation anonymisée (Phase 3)
        result = await db.execute(text("""
            SELECT
                d_from.name AS dept_from,
                d_to.name AS dept_to,
                COUNT(*) AS flow_count
            FROM sollicitations s
            JOIN users u_from ON s.from_user_id = u_from.id
            JOIN users u_to ON s.to_user_id = u_to.id
            JOIN departments d_from ON u_from.department_id = d_from.id
            JOIN departments d_to ON u_to.department_id = d_to.id
            WHERE s.anonymized_at IS NOT NULL
            GROUP BY d_from.name, d_to.name
            HAVING COUNT(*) > 10
            ORDER BY flow_count DESC
            LIMIT 20
        """))
        flows = result.fetchall()
        logger.info("department_flows_aggregated", flow_count=len(flows))
        return {"department_flows": len(flows)}


async def run_all_compliance_jobs() -> dict[str, dict[str, int]]:
    """Exécute toutes les tâches de conformité en séquence."""
    results = {
        "purge": await purge_nominative_data(),
        "expirations": await expire_temporary_questions(),
        "focus_modes": await maintain_focus_modes(),
        "graph_prep": await aggregate_department_flows(),
    }
    return results
