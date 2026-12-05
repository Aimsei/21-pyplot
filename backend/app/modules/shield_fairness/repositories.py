"""Requêtes SQL du domaine shield_fairness (compteurs 7j glissants et sollicitations)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.identity_org.models import Department, User
from app.modules.questions_rerouting.models import Question
from app.modules.shield_fairness.models import Solicitation


async def get_rolling_7d_loads(
    session: AsyncSession, user_ids: Sequence[uuid.UUID], now: datetime
) -> dict[uuid.UUID, int]:
    """Calcule en une requête le nombre de sollicitations reçues sur 7 jours glissants."""
    if not user_ids:
        return {}
    since = now - timedelta(days=7)
    stmt = (
        select(Solicitation.target_user_id, func.count(Solicitation.id))
        .where(
            Solicitation.target_user_id.in_(list(user_ids)),
            Solicitation.created_at >= since,
            Solicitation.status != "rerouted",
        )
        .group_by(Solicitation.target_user_id)
    )
    rows = (await session.execute(stmt)).all()
    return {row[0]: int(row[1]) for row in rows if row[0] is not None}


async def get_user_7d_load(session: AsyncSession, user_id: uuid.UUID, now: datetime) -> int:
    loads = await get_rolling_7d_loads(session, [user_id], now)
    return loads.get(user_id, 0)


async def create_solicitation(session: AsyncSession, solicitation: Solicitation) -> Solicitation:
    session.add(solicitation)
    await session.flush()
    return solicitation


async def list_user_solicitations(
    session: AsyncSession, user_id: uuid.UUID, limit: int = 50
) -> list[
    tuple[
        Solicitation,
        Question | None,
        str | None,
        str | None,
        str,
        str,
    ]
]:
    """Liste les sollicitations envoyées et reçues (non purgées) d'un utilisateur."""
    req_user = aliased(User)
    tgt_user = aliased(User)
    req_dept = aliased(Department)
    tgt_dept = aliased(Department)

    stmt = (
        select(
            Solicitation,
            Question,
            req_user.full_name,
            tgt_user.full_name,
            req_dept.name,
            tgt_dept.name,
        )
        .outerjoin(Question, Question.id == Solicitation.question_id)
        .outerjoin(req_user, req_user.id == Solicitation.requester_id)
        .outerjoin(tgt_user, tgt_user.id == Solicitation.target_user_id)
        .join(req_dept, req_dept.id == Solicitation.requester_department_id)
        .join(tgt_dept, tgt_dept.id == Solicitation.target_department_id)
        .where(
            or_(
                Solicitation.requester_id == user_id,
                Solicitation.target_user_id == user_id,
            )
        )
        .order_by(Solicitation.created_at.desc())
        .limit(limit)
    )
    rows = (await session.execute(stmt)).all()
    return [(r[0], r[1], r[2], r[3], r[4], r[5]) for r in rows]


async def get_solicitation_by_id(
    session: AsyncSession, solicitation_id: uuid.UUID
) -> Solicitation | None:
    return await session.get(Solicitation, solicitation_id)


async def mark_question_solicitations_status(
    session: AsyncSession,
    question_id: uuid.UUID,
    *,
    from_status: str | None = None,
    target_user_id: uuid.UUID | None = None,
    new_status: str,
) -> None:
    stmt = select(Solicitation).where(Solicitation.question_id == question_id)
    if from_status is not None:
        stmt = stmt.where(Solicitation.status == from_status)
    if target_user_id is not None:
        stmt = stmt.where(Solicitation.target_user_id == target_user_id)
    for sol in (await session.scalars(stmt)).all():
        sol.status = new_status
