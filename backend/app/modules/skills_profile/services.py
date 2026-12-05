"""Services métiers du domaine skills_profile (validation 1-clic, droit au masquage)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.modules.skills_profile import repositories
from app.modules.skills_profile.models import Skill, UserSkill
from app.modules.skills_profile.schemas import (
    SkillOut,
    SkillSource,
    UserSkillCreateIn,
    UserSkillOut,
    UserSkillUpdateIn,
)


def _to_user_skill_out(us: UserSkill, skill: Skill) -> UserSkillOut:
    return UserSkillOut(
        id=us.id,
        skill_id=skill.id,
        skill_name=skill.name,
        skill_slug=skill.slug,
        category=skill.category,
        synonyms=list(skill.synonyms),
        proficiency_level=us.proficiency_level,
        source=cast(SkillSource, us.source),
        is_validated_by_user=us.is_validated_by_user,
        is_hidden_by_user=us.is_hidden_by_user,
        last_practiced_at=us.last_practiced_at,
    )


async def search_catalog_skills(session: AsyncSession, query: str | None = None) -> list[SkillOut]:
    skills = await repositories.list_skills(session, query=query)
    return [
        SkillOut(
            id=s.id,
            slug=s.slug,
            name=s.name,
            category=s.category,
            synonyms=list(s.synonyms),
            description=s.description,
        )
        for s in skills
    ]


async def get_profile_skills(session: AsyncSession, user_id: uuid.UUID) -> list[UserSkillOut]:
    rows = await repositories.list_user_skills(session, user_id)
    return [_to_user_skill_out(us, sk) for us, sk in rows]


async def add_self_declared_skill(
    session: AsyncSession, user_id: uuid.UUID, payload: UserSkillCreateIn
) -> UserSkillOut:
    skill = await session.get(Skill, payload.skill_id)
    if skill is None:
        raise NotFoundError("Compétence introuvable dans le référentiel.")
    existing = await repositories.get_user_skill(session, user_id, payload.skill_id)
    if existing is not None:
        raise ConflictError("Cette compétence est déjà présente sur votre profil.")

    us = UserSkill(
        user_id=user_id,
        skill_id=skill.id,
        proficiency_level=payload.proficiency_level,
        source="self_declared",
        is_validated_by_user=True,
        is_hidden_by_user=False,
        last_practiced_at=datetime.now(UTC),
    )
    session.add(us)
    await session.commit()
    await session.refresh(us)
    return _to_user_skill_out(us, skill)


async def update_profile_skill(
    session: AsyncSession,
    user_id: uuid.UUID,
    skill_id: uuid.UUID,
    payload: UserSkillUpdateIn,
) -> UserSkillOut:
    pair = await repositories.get_user_skill(session, user_id, skill_id)
    if pair is None:
        raise NotFoundError("Compétence non associée à votre profil.")
    us, skill = pair
    if payload.is_validated_by_user is not None:
        us.is_validated_by_user = payload.is_validated_by_user
        if payload.is_validated_by_user:
            us.last_practiced_at = datetime.now(UTC)
    if payload.is_hidden_by_user is not None:
        us.is_hidden_by_user = payload.is_hidden_by_user
    if payload.proficiency_level is not None:
        us.proficiency_level = payload.proficiency_level
    await session.commit()
    await session.refresh(us)
    return _to_user_skill_out(us, skill)
