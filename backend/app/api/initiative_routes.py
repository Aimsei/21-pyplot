"""
Routeur API — domaine initiatives (projets/idées).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db_session
from app.db.models import IdeaStatus
from app.modules.initiatives.schemas import (
    DuplicateCheckRequest,
    DuplicateResult,
    ProjectCreate,
    ProjectDTO,
    ProjectUpdate,
)
from app.modules.initiatives.service import (
    create_project,
    find_duplicates,
    get_project,
    list_projects,
    update_project_status,
)

router = APIRouter(prefix="/api/v1/projects", tags=["initiatives"])


@router.post("", response_model=ProjectDTO)
async def post_project(
    data: ProjectCreate,
    db: AsyncSession = Depends(get_db_session),
    author_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> ProjectDTO:
    return await create_project(db, author_id, data)


@router.get("", response_model=list[ProjectDTO])
async def list_all_projects(
    status: IdeaStatus | None = None,
    db: AsyncSession = Depends(get_db_session),
) -> list[ProjectDTO]:
    return await list_projects(db, status=status)


@router.get("/{project_id}", response_model=ProjectDTO)
async def get_project_route(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
) -> ProjectDTO:
    return await get_project(db, project_id)


@router.patch("/{project_id}", response_model=ProjectDTO)
async def patch_project(
    project_id: uuid.UUID,
    data: ProjectUpdate,
    db: AsyncSession = Depends(get_db_session),
    actor_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> ProjectDTO:
    return await update_project_status(db, project_id, data, actor_id)


@router.post("/duplicates", response_model=list[DuplicateResult])
async def check_duplicates(
    data: DuplicateCheckRequest,
    db: AsyncSession = Depends(get_db_session),
) -> list[DuplicateResult]:
    return await find_duplicates(db, data)
