"""
Routeur API — domaine search & ask_routing.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db_session
from app.modules.auth_acl.schemas import AclContext
from app.modules.embeddings_client.service import embed_text
from app.modules.search_matching.schemas import SearchRequest, SearchResponse
from app.modules.search_matching.service import full_search

router = APIRouter(prefix="/api/v1/search", tags=["search"])


@router.post("/experts", response_model=SearchResponse)
async def search_experts(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db_session),
    acl_context: AclContext = Depends(lambda: None),  # Remplacé par dependency auth
) -> SearchResponse:
    """Recherche hybride d'experts — flux principal ask_routing."""
    # 1. Vectorisation de la question
    embedding = await embed_text(request.query)
    # 2. Construction du filtre ACL (pré-filtrage obligatoire)
    from app.modules.auth_acl.service import build_acl_filter
    acl_filter = build_acl_filter(acl_context)
    # 3. Recherche en deux temps
    return await full_search(db, request, embedding, acl_context, acl_filter)
