"""Requêtes SQL du domaine shield_fairness (charge 7 jours glissants)."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.shield_fairness.models import Solicitation


async def get_rolling_7d_loads(
    session: AsyncSession,
    user_ids: list[uuid.UUID],
    now: datetime,
) -> dict[uuid.UUID, int]:
    """Compte les sollicitations reçues sur les 7 derniers jours par utilisateur."""
    if not user_ids:
        return {}
    since = now - timedelta(days=7)
    stmt = (
        select(Solicitation.to_user_id, func.count(Solicitation.id))
        .where(Solicitation.to_user_id.in_(user_ids), Solicitation.created_at >= since)
        .group_by(Solicitation.to_user_id)
    )
    result = await session.execute(stmt)
    return {row[0]: int(row[1]) for row in result.all()}
