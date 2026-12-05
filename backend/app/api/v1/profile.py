"""Routes Mon Profil & Bouclier (`/profile`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.core.deps import get_current_user, get_db_session, get_runtime_config
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.identity_org import services as org_services
from app.modules.identity_org.schemas import UserProfileOut
from app.modules.shield_fairness.schemas import AvailabilityUpdateIn
from app.modules.skills_profile import services as skill_services
from app.modules.skills_profile.schemas import (
    UserSkillCreateIn,
    UserSkillOut,
    UserSkillUpdateIn,
)

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("/me", response_model=UserProfileOut)
async def get_my_profile(
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserProfileOut:
    return await org_services.get_my_profile(session, runtime_cfg, current_user)


@router.patch("/availability", response_model=UserProfileOut)
async def update_availability(
    payload: AvailabilityUpdateIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserProfileOut:
    return await org_services.update_my_availability(session, runtime_cfg, current_user, payload)


@router.post("/skills", response_model=UserSkillOut, status_code=status.HTTP_201_CREATED)
async def add_skill(
    payload: UserSkillCreateIn,
    session: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserSkillOut:
    return await skill_services.add_self_declared_skill(session, current_user.id, payload)


@router.patch("/skills/{skill_id}", response_model=UserSkillOut)
async def update_skill(
    skill_id: uuid.UUID,
    payload: UserSkillUpdateIn,
    session: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserSkillOut:
    return await skill_services.update_profile_skill(session, current_user.id, skill_id, payload)
