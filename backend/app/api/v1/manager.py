"""Routes Espace Manager (`/manager` — réservé manager/director/admin)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.core.deps import (
    get_db_session,
    get_embeddings_client,
    get_runtime_config,
    require_manager_or_admin,
)
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.identity_org import services as org_services
from app.modules.identity_org.schemas import (
    HandoverKitOut,
    JobDescriptionCreateIn,
    JobDescriptionOut,
    JobDescriptionUpdateIn,
    OnboardUserIn,
    UserAssignmentUpdateIn,
    UserDirectoryItem,
)
from app.modules.initiatives import services as init_services
from app.modules.initiatives.schemas import (
    InitiativeDecisionIn,
    InitiativeDetailOut,
    InitiativeOut,
)

router = APIRouter(prefix="/manager", tags=["manager"])


@router.get("/job-descriptions", response_model=list[JobDescriptionOut])
async def list_job_descriptions(
    department_id: uuid.UUID | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    _manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> list[JobDescriptionOut]:
    return await org_services.list_job_descriptions(session, department_id=department_id)


@router.post(
    "/job-descriptions",
    response_model=JobDescriptionOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_job_description(
    payload: JobDescriptionCreateIn,
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    _manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> JobDescriptionOut:
    return await org_services.create_job_description(session, embeddings, payload)


@router.patch("/job-descriptions/{job_id}", response_model=JobDescriptionOut)
async def update_job_description(
    job_id: uuid.UUID,
    payload: JobDescriptionUpdateIn,
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    _manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> JobDescriptionOut:
    return await org_services.update_job_description(session, embeddings, job_id, payload)


@router.post("/users", response_model=UserDirectoryItem, status_code=status.HTTP_201_CREATED)
async def onboard_user(
    payload: OnboardUserIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> UserDirectoryItem:
    return await org_services.onboard_user(session, runtime_cfg, manager, payload)


@router.patch("/users/{user_id}/assignment", response_model=UserDirectoryItem)
async def update_user_assignment(
    user_id: uuid.UUID,
    payload: UserAssignmentUpdateIn,
    session: AsyncSession = Depends(get_db_session),
    manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> UserDirectoryItem:
    return await org_services.update_user_assignment(session, manager, user_id, payload)


@router.get("/pending-ideas", response_model=list[InitiativeOut])
async def list_pending_ideas(
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> list[InitiativeOut]:
    return await init_services.list_initiatives(
        session, runtime_cfg, manager, status="pending_validation"
    )


@router.post("/initiatives/{initiative_id}/decision", response_model=InitiativeDetailOut)
async def decide_idea(
    initiative_id: uuid.UUID,
    payload: InitiativeDecisionIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> InitiativeDetailOut:
    return await init_services.decide_pending_initiative(
        session, runtime_cfg, manager, initiative_id, payload
    )


@router.get("/handover/{user_id}", response_model=HandoverKitOut)
async def get_handover_kit(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> HandoverKitOut:
    return await org_services.build_handover_kit(session, manager, user_id)
