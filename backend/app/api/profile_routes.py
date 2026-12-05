"""
Routeur API — domaine profile & shield.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db_session
from app.modules.shield_fairness.schemas import AvailabilityUpdate, ShieldStatusDTO
from app.modules.shield_fairness.service import get_shield_status, update_availability
from app.modules.skills_profile.schemas import UserSkillDTO, ValidateSkillRequest
from app.modules.skills_profile.service import get_user_skills, validate_or_mask_skill

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])


@router.get("/skills", response_model=list[UserSkillDTO])
async def get_my_skills(
    db: AsyncSession = Depends(get_db_session),
    user_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> list[UserSkillDTO]:
    return await get_user_skills(db, user_id)


@router.post("/skills/{skill_id}/validate", response_model=UserSkillDTO)
async def validate_skill(
    skill_id: uuid.UUID,
    data: ValidateSkillRequest,
    db: AsyncSession = Depends(get_db_session),
    user_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> UserSkillDTO:
    return await validate_or_mask_skill(db, user_id, skill_id, data)


@router.patch("/availability", response_model=ShieldStatusDTO)
async def update_my_availability(
    data: AvailabilityUpdate,
    db: AsyncSession = Depends(get_db_session),
    user_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> ShieldStatusDTO:
    return await update_availability(db, user_id, data)


@router.get("/shield", response_model=ShieldStatusDTO)
async def get_my_shield(
    db: AsyncSession = Depends(get_db_session),
    user_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> ShieldStatusDTO:
    return await get_shield_status(db, user_id)
