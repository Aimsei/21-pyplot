"""
Routeur API — domaine manager workspace.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db_session
from app.modules.identity_org.schemas import (
    HandoverReport,
    JobProfileCreate,
    JobProfileDTO,
    UserDTO,
)
from app.modules.identity_org.service import (
    build_handover_report,
    create_job_profile,
    list_job_profiles,
    onboard_team_member,
)
from app.modules.initiatives.schemas import ProjectDTO
from app.modules.initiatives.service import get_manager_validation_queue

router = APIRouter(prefix="/api/v1/manager", tags=["manager"])


@router.post("/job-profiles", response_model=JobProfileDTO)
async def post_job_profile(
    data: JobProfileCreate,
    db: AsyncSession = Depends(get_db_session),
    manager_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> JobProfileDTO:
    return await create_job_profile(db, data, manager_id)


@router.get("/job-profiles", response_model=list[JobProfileDTO])
async def get_job_profiles(
    db: AsyncSession = Depends(get_db_session),
    manager_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> list[JobProfileDTO]:
    return await list_job_profiles(db, manager_id=manager_id)


@router.post("/onboard", response_model=UserDTO)
async def onboard_member(
    email: str,
    display_name: str,
    department_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db_session),
    manager_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> UserDTO:
    return await onboard_team_member(db, manager_id, email, display_name, department_id)


@router.get("/validation-queue", response_model=list[ProjectDTO])
async def get_validation_queue(
    db: AsyncSession = Depends(get_db_session),
    manager_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> list[ProjectDTO]:
    return await get_manager_validation_queue(db, manager_id)


@router.get("/handover/{user_id}", response_model=HandoverReport)
async def get_handover(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
) -> HandoverReport:
    return await build_handover_report(db, user_id)
