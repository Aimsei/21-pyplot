"""Client d'embeddings — port abstrait + implémentations HTTP et hash local (CI)."""

from __future__ import annotations

import hashlib
from typing import Literal, Protocol

import httpx


class EmbeddingsPort(Protocol):
    """Port d'abstraction pour le service d'embeddings."""

    async def embed_one(
        self, text: str, *, input_type: Literal["query", "document"] = "query"
    ) -> list[float]: ...

    @property
    def model_name(self) -> str: ...


class HttpEmbeddingsClient:
    """Client HTTP vers le microservice d'embeddings local (air-gapped)."""

    def __init__(
        self, base_url: str, *, expected_dimension: int, timeout_seconds: float = 15.0
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._dim = expected_dimension
        self._timeout = timeout_seconds
        self._model = "remote"

    async def embed_one(
        self, text: str, *, input_type: Literal["query", "document"] = "query"
    ) -> list[float]:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(
                f"{self._base_url}/embed",
                json={"text": text, "input_type": input_type},
            )
            resp.raise_for_status()
            vec = resp.json()["embedding"]
            if len(vec) != self._dim:
                raise ValueError(f"Dimension embedding invalide: {len(vec)} != {self._dim}")
            return [float(v) for v in vec]

    @property
    def model_name(self) -> str:
        return self._model


class LocalHashEmbeddingsClient:
    """Embeddings déterministes par hash local (CI hors-ligne, 0 téléchargement)."""

    def __init__(self, *, expected_dimension: int = 384) -> None:
        self._dim = expected_dimension

    async def embed_one(
        self, text: str, *, input_type: Literal["query", "document"] = "query"
    ) -> list[float]:
        vec = [0.0] * self._dim
        for tok in text.lower().split():
            h = hashlib.sha256(f"{input_type}:{tok}".encode()).digest()
            idx = int.from_bytes(h[:4], "big") % self._dim
            vec[idx] += 1.0
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [round(v / norm, 6) for v in vec]

    @property
    def model_name(self) -> str:
        return "local-ngram-hash-v1"
