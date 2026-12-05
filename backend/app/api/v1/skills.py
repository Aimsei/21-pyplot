"""Routes du domaine skills_profile."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.deps_auth import CurrentUser
from app.core.deps import DbSession
from app.modules.skills_profile.schemas import (
    SkillActionIn,
    SkillClaimIn,
    UserSkillOut,
)
from app.modules.skills_profile.services import act_on_skill, claim_skill, list_my_skills

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("/me", response_model=list[UserSkillOut])
async def my_skills(db: DbSession, user: CurrentUser) -> list[UserSkillOut]:
    return await list_my_skills(db, user)


@router.post("/claim", response_model=UserSkillOut, status_code=201)
async def claim(db: DbSession, user: CurrentUser, payload: SkillClaimIn) -> UserSkillOut:
    return await claim_skill(db, user, payload)


@router.post("/{skill_id}/action", status_code=204)
async def action(
    skill_id: uuid.UUID, db: DbSession, user: CurrentUser, payload: SkillActionIn
) -> None:
    await act_on_skill(db, user, str(skill_id), payload)
