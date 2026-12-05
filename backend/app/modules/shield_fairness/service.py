"""
Service shield_fairness — protection des experts, lissage, mode Focus et badges UX.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_config
from app.core.errors import ForbiddenError, ValidationError_
from app.core.logging import get_logger
from app.db.models import AvailabilityStatus, Solicitation, User
from app.modules.shield_fairness.schemas import (
    AvailabilityUpdate,
    ShieldStatusDTO,
    SolicitationRecord,
)

logger = get_logger(__name__)


async def record_solicitation(
    db: AsyncSession, record: SolicitationRecord
) -> None:
    """Enregistre une sollicitation reçue (compteur glissant 7 jours)."""
    sol = Solicitation(
        from_user_id=record.from_user_id,
        to_user_id=record.to_user_id,
        is_urgent=record.is_urgent,
        question_id=record.question_id,
    )
    db.add(sol)
    await db.flush()


async def count_recent_solicitations(
    db: AsyncSession, user_id: uuid.UUID, days: int = 7
) -> int:
    """Compte les sollicitations reçues sur les N derniers jours."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(
        select(func.count())
        .select_from(Solicitation)
        .where(
            Solicitation.to_user_id == user_id,
            Solicitation.anonymized_at.is_(None),
            Solicitation.created_at >= since,
        )
    )
    return result.scalar() or 0


def compute_smoothing_multiplier(solicitation_count: int, weekly_quota: int) -> float:
    """Calcule le multiplicateur de lissage (décroissance progressive, pas de blocage dur).

    Retourne un facteur entre `smoothing_factor` (config) et 1.0.
    """
    config = get_config()
    curve = config.shield.get("smoothing_curve", "linear")
    factor = config.shield.get("smoothing_factor", 0.5)

    if solicitation_count <= weekly_quota:
        return 1.0

    excess = solicitation_count - weekly_quota
    if curve == "linear":
        return max(1.0 - (excess * 0.1), factor)
    elif curve == "exponential":
        return max(factor ** (excess / weekly_quota), factor)
    elif curve == "step":
        return factor if excess > 0 else 1.0
    return 1.0


async def update_availability(
    db: AsyncSession, user_id: uuid.UUID, data: AvailabilityUpdate
) -> ShieldStatusDTO:
    """Met à jour la disponibilité d'un utilisateur avec vérification du plafond Focus."""
    config = get_config()
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise ValidationError_(f"Utilisateur {user_id} introuvable")

    if data.status == AvailabilityStatus.FOCUS:
        if data.focus_until is None:
            raise ValidationError_("Le mode Focus nécessite une date de fin")
        # Vérifier le plafond selon le rôle depuis la config runtime
        role_key = "manager" if user.hierarchical_level >= 4 else (
            "intern" if user.hierarchical_level == 1 and "intern" in (user.email or "") else "default"
        )
        max_days = config.shield["focus_max_duration_days_by_role"].get(role_key, 14)
        max_until = datetime.now(timezone.utc) + timedelta(days=max_days)
        if data.focus_until > max_until:
            raise ForbiddenError(
                f"Durée max du mode Focus dépassée pour ce rôle ({max_days} jours max)"
            )
        user.focus_until = data.focus_until

    user.availability = data.status
    if data.weekly_quota is not None:
        user.weekly_quota = data.weekly_quota

    await db.flush()
    return await get_shield_status(db, user_id)


async def get_shield_status(db: AsyncSession, user_id: uuid.UUID) -> ShieldStatusDTO:
    """Retourne le statut complet du bouclier pour un utilisateur."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise ValidationError_(f"Utilisateur {user_id} introuvable")

    count = await count_recent_solicitations(db, user_id)
    multiplier = compute_smoothing_multiplier(count, user.weekly_quota)

    badges: list[str] = []
    if count > user.weekly_quota * 1.5:
        badges.append("Très sollicité cette semaine")
    if user.availability == AvailabilityStatus.URGENCY_ONLY:
        badges.append("Urgences uniquement")
    if user.availability == AvailabilityStatus.FOCUS:
        badges.append("Mode Focus actif")

    return ShieldStatusDTO(
        user_id=user.id,
        availability=user.availability,
        weekly_quota=user.weekly_quota,
        sollicitations_last_7_days=count,
        smoothing_multiplier=round(multiplier, 3),
        badges=badges,
    )


async def lift_expired_focus_modes(db: AsyncSession) -> int:
    """Lève automatiquement les modes Focus expirés (appelé par compliance_jobs)."""
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(User).where(
            User.availability == AvailabilityStatus.FOCUS,
            User.focus_until.isnot(None),
            User.focus_until <= now,
        )
    )
    users = result.scalars().all()
    for user in users:
        user.availability = AvailabilityStatus.AVAILABLE
        user.focus_until = None
    await db.flush()
    if users:
        logger.info("focus_modes_lifted", count=len(users))
    return len(users)
