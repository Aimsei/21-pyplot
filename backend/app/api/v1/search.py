"""Route de recherche hybride (ask_routing)."""

from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Request

from app.api.deps_auth import CurrentUser
from app.core.deps import DbSession, RuntimeDep
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.search_matching.schemas import AskSearchIn, AskSearchOut
from app.modules.search_matching.services import ask_search

router = APIRouter(prefix="/search", tags=["search"])


def _embeddings(request: Request) -> EmbeddingsPort:
    return cast(EmbeddingsPort, request.app.state.embeddings_client)


@router.post("/experts", response_model=AskSearchOut)
async def search_experts(
    payload: AskSearchIn,
    db: DbSession,
    rcfg: RuntimeDep,
    user: CurrentUser,
    request: Request,
) -> AskSearchOut:
    emb = _embeddings(request)
    return await ask_search(
        db,
        emb,
        rcfg,
        user,
        payload,
        embedding_model_name=emb.model_name,
    )
