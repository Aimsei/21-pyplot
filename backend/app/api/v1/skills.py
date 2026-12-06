"""Routes des référentiels partagés (`/skills`, `/departments`, `/security-groups`, `/users/directory`)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db_session
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.identity_org import services as org_services
from app.modules.identity_org.schemas import (
    DepartmentOut,
    JobDescriptionOut,
    SecurityGroupOut,
    UserDirectoryItem,
)
from app.modules.skills_profile import services as skill_services
from app.modules.skills_profile.schemas import SkillOut

router = APIRouter(tags=["reference"])


@router.get("/skills", response_model=list[SkillOut])
async def list_skills(
    q: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[SkillOut]:
    return await skill_services.search_catalog_skills(session, query=q)


@router.get("/departments", response_model=list[DepartmentOut])
async def list_departments(
    session: AsyncSession = Depends(get_db_session),
    _current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[DepartmentOut]:
    return await org_services.list_departments(session)


@router.get("/job-descriptions", response_model=list[JobDescriptionOut])
async def list_job_descriptions_public(
    department_id: uuid.UUID | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[JobDescriptionOut]:
    return await org_services.list_job_descriptions(session, department_id=department_id)


@router.get("/security-groups", response_model=list[SecurityGroupOut])
async def list_security_groups(
    session: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[SecurityGroupOut]:
    return await org_services.list_security_groups(session, viewer=current_user)


@router.get("/users/directory", response_model=list[UserDirectoryItem])
async def list_directory(
    session: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[UserDirectoryItem]:
    visible_gids = None if current_user.is_admin else current_user.group_ids
    return await org_services.list_user_directory(
        session,
        include_groups=current_user.is_manager_or_admin,
        visible_group_ids=visible_gids,
    )
