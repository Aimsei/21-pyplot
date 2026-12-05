"""Requêtes SQL du domaine skills_profile."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.skills_profile.models import Skill, UserSkill


async def get_or_create_skill(session: AsyncSession, name: str) -> Skill:
    result = await session.execute(select(Skill).where(Skill.name == name))
    skill = result.scalar_one_or_none()
    if skill is None:
        skill = Skill(name=name, category="general", synonyms=[])
        session.add(skill)
        await session.flush()
    return skill


async def list_user_skills(
    session: AsyncSession, user_id: uuid.UUID
) -> list[tuple[UserSkill, Skill]]:
    stmt = (
        select(UserSkill, Skill)
        .join(Skill, UserSkill.skill_id == Skill.id)
        .where(UserSkill.user_id == user_id)
    )
    return list((await session.execute(stmt)).all())


async def set_user_skill_status(
    session: AsyncSession, user_id: uuid.UUID, skill_id: uuid.UUID, status: str
) -> UserSkill | None:
    result = await session.execute(
        select(UserSkill).where(UserSkill.user_id == user_id, UserSkill.skill_id == skill_id)
    )
    us = result.scalar_one_or_none()
    if us is not None:
        us.validation_status = status
        await session.flush()
    return us
