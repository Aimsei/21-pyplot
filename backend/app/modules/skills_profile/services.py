"""Services du domaine skills_profile (maîtrise 1-clic, masquage)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.skills_profile import repositories
from app.modules.skills_profile.schemas import (
    SkillActionIn,
    SkillClaimIn,
    SkillOut,
    UserSkillOut,
)


async def list_my_skills(session: AsyncSession, user: AuthenticatedUser) -> list[UserSkillOut]:
    rows = await repositories.list_user_skills(session, user.id)
    return [
        UserSkillOut(
            skill=SkillOut(
                id=s.id, name=s.name, category=s.category, synonyms=list(s.synonyms or [])
            ),
            proficiency_level=us.proficiency_level,
            validation_status=us.validation_status,
            last_practiced_at=us.last_practiced_at,
        )
        for us, s in rows
    ]


async def claim_skill(
    session: AsyncSession, user: AuthenticatedUser, payload: SkillClaimIn
) -> UserSkillOut:
    skill = await repositories.get_or_create_skill(session, payload.skill_name)
    from app.modules.skills_profile.models import UserSkill

    rows = await repositories.list_user_skills(session, user.id)
    existing = next((us for us, _ in rows if us.skill_id == skill.id), None)
    if existing is None:
        existing = UserSkill(
            user_id=user.id,
            skill_id=skill.id,
            proficiency_level=payload.proficiency_level,
            validation_status="pending",
            last_practiced_at=datetime.now(UTC),
        )
        session.add(existing)
        await session.flush()
    return UserSkillOut(
        skill=SkillOut(id=skill.id, name=skill.name, category=skill.category, synonyms=[]),
        proficiency_level=existing.proficiency_level,
        validation_status=existing.validation_status,
        last_practiced_at=existing.last_practiced_at,
    )


async def act_on_skill(
    session: AsyncSession, user: AuthenticatedUser, skill_id: str, payload: SkillActionIn
) -> None:
    import uuid as _uuid

    sid = _uuid.UUID(skill_id)
    us = await repositories.set_user_skill_status(
        session, user.id, sid, "validated" if payload.action == "validate" else "masked"
    )
    if us is None:
        raise NotFoundError("Compétence utilisateur introuvable.")
