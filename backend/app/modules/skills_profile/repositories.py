"""Requêtes SQL du domaine skills_profile."""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.skills_profile.models import Skill, UserSkill


async def list_skills(
    session: AsyncSession, query: str | None = None, limit: int = 100
) -> list[Skill]:
    stmt = select(Skill)
    if query and query.strip():
        q = f"%{query.strip()}%"
        stmt = stmt.where(
            or_(
                Skill.name.ilike(q),
                Skill.category.ilike(q),
                func.array_to_string(Skill.synonyms, " ").ilike(q),
            )
        )
    stmt = stmt.order_by(Skill.category.asc(), Skill.name.asc()).limit(limit)
    return list((await session.scalars(stmt)).all())


async def list_user_skills(
    session: AsyncSession, user_id: uuid.UUID
) -> list[tuple[UserSkill, Skill]]:
    stmt = (
        select(UserSkill, Skill)
        .join(Skill, Skill.id == UserSkill.skill_id)
        .where(UserSkill.user_id == user_id)
        .order_by(
            UserSkill.is_hidden_by_user.asc(),
            UserSkill.is_validated_by_user.asc(),
            Skill.name.asc(),
        )
    )
    rows = (await session.execute(stmt)).all()
    return [(r[0], r[1]) for r in rows]


async def get_user_skill(
    session: AsyncSession, user_id: uuid.UUID, skill_id: uuid.UUID
) -> tuple[UserSkill, Skill] | None:
    stmt = (
        select(UserSkill, Skill)
        .join(Skill, Skill.id == UserSkill.skill_id)
        .where(UserSkill.user_id == user_id, UserSkill.skill_id == skill_id)
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1]) if row else None
