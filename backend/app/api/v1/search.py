"""Route principale de recherche hybride en 2 temps (`/search/ask`)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig
from app.core.deps import (
    get_build_config,
    get_current_user,
    get_db_session,
    get_embeddings_client,
    get_runtime_config,
)
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.search_matching import services as search_services
from app.modules.search_matching.schemas import AskSearchIn, AskSearchOut

router = APIRouter(prefix="/search", tags=["search"])


@router.post("/ask", response_model=AskSearchOut)
async def ask_experts(
    payload: AskSearchIn,
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    build_cfg: BuildConfig = Depends(get_build_config),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AskSearchOut:
    return await search_services.ask_search(
        session,
        embeddings,
        runtime_cfg,
        current_user,
        payload,
        embedding_model_name=build_cfg.embedding.model_name,
    )
