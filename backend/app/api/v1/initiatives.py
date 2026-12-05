"""Routes Projets & Idées (`/initiatives`) avec pre-filtering ACL strict."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.core.deps import (
    get_current_user,
    get_db_session,
    get_embeddings_client,
    get_runtime_config,
)
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.initiatives import services as init_services
from app.modules.initiatives.schemas import (
    CriticalFriendOut,
    InitiativeCreateIn,
    InitiativeDetailOut,
    InitiativeMergeIn,
    InitiativeOut,
    InitiativeUpdateIn,
    SimilarityCheckIn,
    SimilarityCheckOut,
)

router = APIRouter(prefix="/initiatives", tags=["initiatives"])


@router.get("", response_model=list[InitiativeOut])
async def list_initiatives(
    initiative_status: str | None = Query(default=None, alias="status"),
    department_id: uuid.UUID | None = Query(default=None),
    visibility: str | None = Query(default=None),
    q: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[InitiativeOut]:
    return await init_services.list_initiatives(
        session,
        runtime_cfg,
        current_user,
        status=initiative_status,
        department_id=department_id,
        visibility=visibility,
        q=q,
    )


@router.post("/check-similarity", response_model=SimilarityCheckOut)
async def check_similarity(
    payload: SimilarityCheckIn,
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> SimilarityCheckOut:
    return await init_services.check_similarity(
        session, embeddings, runtime_cfg, current_user, payload
    )


@router.post("", response_model=InitiativeDetailOut, status_code=status.HTTP_201_CREATED)
async def create_initiative(
    payload: InitiativeCreateIn,
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> InitiativeDetailOut:
    return await init_services.create_initiative(
        session, embeddings, runtime_cfg, current_user, payload
    )


@router.get("/{initiative_id}", response_model=InitiativeDetailOut)
async def get_initiative(
    initiative_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> InitiativeDetailOut:
    return await init_services.get_initiative_detail(
        session, runtime_cfg, current_user, initiative_id
    )


@router.patch("/{initiative_id}", response_model=InitiativeDetailOut)
async def update_initiative(
    initiative_id: uuid.UUID,
    payload: InitiativeUpdateIn,
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> InitiativeDetailOut:
    return await init_services.update_initiative(
        session, embeddings, runtime_cfg, current_user, initiative_id, payload
    )


@router.post("/{initiative_id}/merge", response_model=InitiativeDetailOut)
async def merge_initiative(
    initiative_id: uuid.UUID,
    payload: InitiativeMergeIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> InitiativeDetailOut:
    return await init_services.merge_initiatives(
        session, runtime_cfg, current_user, initiative_id, payload
    )


@router.get("/{initiative_id}/critical-friends", response_model=list[CriticalFriendOut])
async def get_critical_friends(
    initiative_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[CriticalFriendOut]:
    return await init_services.suggest_critical_friends(
        session, runtime_cfg, current_user, initiative_id
    )
