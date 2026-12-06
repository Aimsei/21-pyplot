"""Logique métier du bouclier anti-sur-sollicitation, lissage et mode Focus.

Règle clé : le multiplicateur de lissage ne descend JAMAIS à 0 (`min_multiplier > 0`),
afin de ne jamais censurer une question lorsqu'il n'existe qu'un seul expert interne.
"""

from __future__ import annotations

import math
import uuid
from datetime import UTC, datetime, timedelta
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import MessagingChannel, RuntimeConfig, UrgencyLevel, UserRole
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import check_urgency_permission, question_is_visible
from app.modules.connectors.services import build_contextualized_contact
from app.modules.identity_org.models import Department, User
from app.modules.questions_rerouting.models import Question
from app.modules.questions_rerouting.repositories import fetch_user_group_ids
from app.modules.shield_fairness import repositories
from app.modules.shield_fairness.models import Solicitation
from app.modules.shield_fairness.schemas import (
    AvailabilityStatus,
    SmoothingBreakdown,
    SolicitationCreateIn,
    SolicitationOut,
)


def compute_smoothing_multiplier(
    runtime_config: RuntimeConfig,
    *,
    load_7d: int,
    weekly_quota_max: int,
    availability_status: str,
    focus_until: datetime | None,
    urgency_level: UrgencyLevel = "normal",
    urgency_allowed: bool = True,
    now: datetime | None = None,
) -> SmoothingBreakdown:
    """Calcule de manière déterministe le facteur de lissage `F_lissage` et les badges UX."""
    ref_now = now or datetime.now(UTC)
    cfg = runtime_config.shield_fairness
    curve = cfg.smoothing_curve
    quota = max(1, weekly_quota_max)
    ratio = load_7d / quota

    if load_7d <= 0:
        load_mult = 1.0
    elif curve.type == "exponential":
        load_mult = math.exp(-curve.overload_steepness * ratio)
    else:
        # inverse_power : décroissance douce sous le quota, plus marquée au-delà
        load_mult = 1.0 / (1.0 + curve.overload_steepness * (ratio**1.8))

    load_mult = max(curve.min_multiplier, min(1.0, load_mult))
    is_heavy = ratio >= cfg.high_load_badge_ratio

    # Un mode Focus expiré redevient immédiatement `open` dans le scoring
    effective_avail: AvailabilityStatus
    if availability_status == "focus" and focus_until is not None and focus_until > ref_now:
        effective_avail = "focus"
    elif availability_status == "urgent_only":
        effective_avail = "urgent_only"
    else:
        effective_avail = "open"

    is_effective_urgent = urgency_level in ("high", "critical") and urgency_allowed
    if effective_avail == "open":
        avail_mult = 1.0
    elif effective_avail == "urgent_only":
        avail_mult = 1.0 if is_effective_urgent else curve.urgent_only_multiplier
    else:
        avail_mult = (
            curve.focus_urgent_multiplier if is_effective_urgent else curve.focus_multiplier
        )

    combined = max(curve.min_multiplier * 0.5, round(load_mult * avail_mult, 4))

    badges: list[str] = []
    if effective_avail == "open":
        badges.append("Disponible")
    elif effective_avail == "urgent_only":
        badges.append("Urgences uniquement")
    elif focus_until is not None:
        badges.append(f"Mode Focus jusqu'au {focus_until.strftime('%d/%m/%Y')}")

    if is_heavy:
        badges.append("Très sollicité cette semaine")

    return SmoothingBreakdown(
        load_7d=load_7d,
        weekly_quota_max=quota,
        load_ratio=round(ratio, 3),
        is_heavily_solicited=is_heavy,
        effective_availability=effective_avail,
        focus_until=focus_until if effective_avail == "focus" else None,
        load_multiplier=round(load_mult, 4),
        availability_multiplier=round(avail_mult, 4),
        combined_multiplier=round(combined, 4),
        badges=badges,
    )


def _to_utc(dt: datetime) -> datetime:
    return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)


def compute_focus_cooldown_until(
    runtime_config: RuntimeConfig,
    *,
    current_status: str = "open",
    current_focus_until: datetime | None = None,
    last_focus_ended_at: datetime | None = None,
    now: datetime | None = None,
) -> datetime | None:
    """Retourne la date UTC de fin de carence Focus si une réactivation est bloquée, sinon None."""
    cooldown_days = runtime_config.shield_fairness.focus_mode.cooldown_days_between_focus
    if cooldown_days <= 0:
        return None
    ref_now = _to_utc(now) if now is not None else datetime.now(UTC)

    norm_current_until = _to_utc(current_focus_until) if current_focus_until is not None else None
    if (
        current_status == "focus"
        and norm_current_until is not None
        and norm_current_until > ref_now
    ):
        # Déjà en mode Focus actif : autoriser l'ajustement du quota ou de la date dans le plafond
        return None

    candidates: list[datetime] = []
    if last_focus_ended_at is not None:
        candidates.append(_to_utc(last_focus_ended_at))
    if (
        current_status == "focus"
        and norm_current_until is not None
        and norm_current_until <= ref_now
    ):
        candidates.append(norm_current_until)

    if not candidates:
        return None
    effective_ended = max(candidates)
    unlock_at = effective_ended + timedelta(days=cooldown_days)
    return unlock_at if unlock_at > ref_now else None


def validate_focus_window(
    runtime_config: RuntimeConfig,
    *,
    role: UserRole,
    availability_status: AvailabilityStatus,
    focus_until: datetime | None,
    current_status: str = "open",
    current_focus_until: datetime | None = None,
    last_focus_ended_at: datetime | None = None,
    now: datetime | None = None,
) -> datetime | None:
    """Valide et borne la date de fin du mode Focus + délai de carence selon `runtime.yaml`."""
    ref_now = _to_utc(now) if now is not None else datetime.now(UTC)
    if availability_status != "focus":
        return None

    focus_cfg = runtime_config.shield_fairness.focus_mode
    cooldown_until = compute_focus_cooldown_until(
        runtime_config,
        current_status=current_status,
        current_focus_until=current_focus_until,
        last_focus_ended_at=last_focus_ended_at,
        now=ref_now,
    )
    if cooldown_until is not None:
        raise AppError(
            f"Délai de carence actif : un intervalle de {focus_cfg.cooldown_days_between_focus} "
            f"jours est requis entre deux périodes Focus "
            f"(prochaine activation possible le {cooldown_until.strftime('%d/%m/%Y')})."
        )

    max_days = focus_cfg.max_duration_days_by_role[role]
    if focus_until is None:
        default_days = min(focus_cfg.default_duration_days, max_days)
        return ref_now + timedelta(days=default_days)

    normalized = _to_utc(focus_until)
    if normalized <= ref_now:
        raise AppError("La date de fin du mode Focus doit être dans le futur.")

    # Borne à la fin de journée UTC du jour J + max_days (cohérent avec `<input type="date">`)
    max_end = (ref_now + timedelta(days=max_days)).replace(
        hour=23, minute=59, second=59, microsecond=999999
    )
    if normalized > max_end:
        raise AppError(
            f"Durée maximale du mode Focus dépassée : votre rôle ({role}) est plafonné à "
            f"{max_days} jours selon la configuration runtime."
        )
    return normalized


async def create_direct_solicitation(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
    payload: SolicitationCreateIn,
) -> SolicitationOut:
    """Enregistre une mise en relation directe après contrôle de la matrice d'urgence."""
    target = await session.get(User, payload.target_user_id)
    if target is None or not target.is_active:
        raise NotFoundError("Expert cible introuvable.")

    if payload.channel not in runtime_config.connectors.messaging.enabled_channels:
        raise AppError(f"Canal de messagerie non activé : {payload.channel}")

    urg_check = check_urgency_permission(
        runtime_config,
        requester_role=current_user.role,
        requester_level=current_user.hierarchy_level,
        target_level=target.hierarchy_level,
        urgency_level=payload.urgency_level,
        urgency_reason=payload.urgency_reason,
        require_reason_check=True,
    )
    if not urg_check.allowed:
        raise ForbiddenError(urg_check.reason or "Niveau d'urgence non autorisé.")

    if payload.question_id is not None:
        linked_q = await session.get(Question, payload.question_id)
        if linked_q is None or not question_is_visible(
            current_user.id,
            current_user.group_ids,
            visibility=linked_q.visibility,
            allowed_group_ids=linked_q.allowed_group_ids,
            is_private_ephemeral=linked_q.is_private_ephemeral,
            author_id=linked_q.author_id,
            final_referent_id=linked_q.final_referent_id,
        ):
            raise NotFoundError("Question associée introuvable.")
        if linked_q.visibility == "restricted":
            target_gids = await fetch_user_group_ids(session, target.id)
            if not (set(linked_q.allowed_group_ids) & target_gids):
                raise ForbiddenError(
                    "L'expert cible n'est pas habilité pour cette question restreinte."
                )

    sol = Solicitation(
        question_id=payload.question_id,
        requester_id=current_user.id,
        target_user_id=target.id,
        requester_department_id=current_user.department_id,
        target_department_id=target.department_id,
        primary_skill_id=payload.primary_skill_id,
        urgency_level=payload.urgency_level,
        urgency_reason=payload.urgency_reason,
        channel=payload.channel,
        status="sent",
    )
    await repositories.create_solicitation(session, sol)
    tgt_dept = await session.get(Department, target.department_id)
    await session.commit()

    contact = build_contextualized_contact(
        runtime_config,
        target_name=target.full_name,
        target_email=target.email,
        requester_name=current_user.full_name,
        question_text=payload.question_text,
        urgency_level=payload.urgency_level,
    )
    return SolicitationOut(
        id=sol.id,
        question_id=sol.question_id,
        question_text=payload.question_text,
        requester_id=current_user.id,
        requester_name=current_user.full_name,
        target_user_id=target.id,
        target_name=target.full_name,
        requester_department_name=current_user.department_name,
        target_department_name=tgt_dept.name if tgt_dept else "",
        direction="sent",
        urgency_level=cast(UrgencyLevel, sol.urgency_level),
        channel=cast(MessagingChannel, sol.channel),
        status=sol.status,
        was_useful=sol.was_useful,
        created_at=sol.created_at,
        contact=contact,
    )


async def list_my_solicitations(
    session: AsyncSession, current_user: AuthenticatedUser
) -> list[SolicitationOut]:
    rows = await repositories.list_user_solicitations(session, current_user.id)
    out: list[SolicitationOut] = []
    for sol, question, req_name, tgt_name, req_dept_name, tgt_dept_name in rows:
        direction = "sent" if sol.requester_id == current_user.id else "received"
        q_visible = question is not None and question_is_visible(
            current_user.id,
            current_user.group_ids,
            visibility=question.visibility,
            allowed_group_ids=question.allowed_group_ids,
            is_private_ephemeral=question.is_private_ephemeral,
            author_id=question.author_id,
            final_referent_id=question.final_referent_id,
        )
        out.append(
            SolicitationOut(
                id=sol.id,
                question_id=sol.question_id if q_visible else None,
                question_text=(
                    question.question_text
                    if (question is not None and q_visible)
                    else ("[Contenu masqué : accès restreint]" if question is not None else None)
                ),
                question_status=question.status if (question is not None and q_visible) else None,
                resolution_notes=(
                    question.resolution_notes if (question is not None and q_visible) else None
                ),
                resolution_links=(
                    list(question.resolution_links) if (question is not None and q_visible) else []
                ),
                resolution_attachment_ref=(
                    question.resolution_attachment_ref
                    if (question is not None and q_visible)
                    else None
                ),
                requester_id=sol.requester_id,
                requester_name=req_name,
                target_user_id=sol.target_user_id,
                target_name=tgt_name,
                requester_department_name=req_dept_name,
                target_department_name=tgt_dept_name,
                direction=direction,
                urgency_level=cast(UrgencyLevel, sol.urgency_level),
                channel=cast(MessagingChannel, sol.channel),
                status=sol.status,
                was_useful=sol.was_useful,
                created_at=sol.created_at,
            )
        )
    return out


async def record_solicitation_feedback(
    session: AsyncSession,
    current_user: AuthenticatedUser,
    solicitation_id: uuid.UUID,
    *,
    was_useful: bool,
) -> SolicitationOut:
    sol = await repositories.get_solicitation_by_id(session, solicitation_id)
    if sol is None:
        raise NotFoundError("Sollicitation introuvable.")
    if sol.requester_id != current_user.id:
        raise ForbiddenError("Seul le demandeur peut évaluer l'utilité de la mise en relation.")
    sol.was_useful = was_useful
    await session.commit()
    mine = await list_my_solicitations(session, current_user)
    for item in mine:
        if item.id == solicitation_id:
            return item
    raise NotFoundError("Sollicitation introuvable.")
