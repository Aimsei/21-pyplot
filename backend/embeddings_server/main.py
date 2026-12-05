"""Serveur HTTP FastAPI minimal pour le conteneur d'embeddings local (offline)."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from providers import EmbeddingProvider, InputType, build_provider

_provider: EmbeddingProvider | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    global _provider
    cfg_path = Path(os.environ.get("BUILD_CONFIG_PATH", "/app/config/build.yaml"))
    # Strictement hors-ligne au runtime
    _provider = build_provider(cfg_path, allow_download=False)
    yield
    _provider = None


app = FastAPI(title="Relations Local Embeddings Service", version="0.1.0", lifespan=lifespan)


class EmbedRequest(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=128)
    input_type: InputType = "passage"


class EmbedResponse(BaseModel):
    model: str
    provider: str
    dimension: int
    embeddings: list[list[float]]


class HealthResponse(BaseModel):
    status: str
    provider: str
    model: str
    dimension: int
    offline_enforced: bool


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    if _provider is None:
        raise HTTPException(status_code=503, detail="Embedding provider not initialized")
    return HealthResponse(
        status="ok",
        provider=_provider.provider_name,
        model=_provider.model_name,
        dimension=_provider.dimension,
        offline_enforced=True,
    )


@app.post("/embed", response_model=EmbedResponse)
def embed(payload: EmbedRequest) -> EmbedResponse:
    if _provider is None:
        raise HTTPException(status_code=503, detail="Embedding provider not initialized")
    vectors = _provider.embed(payload.texts, input_type=payload.input_type)
    return EmbedResponse(
        model=_provider.model_name,
        provider=_provider.provider_name,
        dimension=_provider.dimension,
        embeddings=vectors,
    )
