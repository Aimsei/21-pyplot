"""Endpoints de santé (`/health/live` et `/health`)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig
from app.core.deps import (
    get_build_config,
    get_db_session,
    get_embeddings_client,
    get_runtime_config,
)
from app.modules.embeddings_client.services import EmbeddingsPort

router = APIRouter(tags=["health"])


class LiveOut(BaseModel):
    status: str
    version: str


class HealthOut(BaseModel):
    status: str
    version: str
    db: str
    pgvector: bool
    embeddings: str
    embedding_model: str
    embedding_dimension: int
    dimension_match: bool
    auth_mode: str


@router.get("/health/live", response_model=LiveOut)
async def liveness(build_cfg: BuildConfig = Depends(get_build_config)) -> LiveOut:
    return LiveOut(status="ok", version=build_cfg.app.version)


@router.get("/health", response_model=HealthOut)
async def readiness(
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    build_cfg: BuildConfig = Depends(get_build_config),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
) -> HealthOut:
    db_ok = "ok"
    pgvector_ok = False
    try:
        pgvector_ok = bool(
            await session.scalar(
                text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")
            )
        )
    except Exception:
        db_ok = "error"

    emb_status = "ok"
    dim_match = False
    try:
        eh = await embeddings.health()
        dim_match = eh.dimension == build_cfg.embedding.dimension
        if not dim_match:
            emb_status = "dimension_mismatch"
    except Exception:
        emb_status = "unavailable"

    overall = "ok" if (db_ok == "ok" and pgvector_ok and emb_status == "ok") else "degraded"
    if overall != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthOut(
        status=overall,
        version=build_cfg.app.version,
        db=db_ok,
        pgvector=pgvector_ok,
        embeddings=emb_status,
        embedding_model=build_cfg.embedding.model_name,
        embedding_dimension=build_cfg.embedding.dimension,
        dimension_match=dim_match,
        auth_mode=runtime_cfg.auth.mode,
    )
