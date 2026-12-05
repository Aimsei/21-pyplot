"""Schémas Pydantic du module embeddings_client."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

EmbedInputType = Literal["query", "passage"]


class EmbeddingsHealth(BaseModel):
    status: str
    provider: str
    model: str
    dimension: int
    offline_enforced: bool


class InitiativeEmbeddingPair(BaseModel):
    """Séparation explicite entre vecteur public et vecteur privé d'une initiative."""

    public_embedding: list[float] | None
    private_embedding: list[float] | None
