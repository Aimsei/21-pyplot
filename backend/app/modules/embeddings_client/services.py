"""Client HTTP asynchrone vers le conteneur local `embeddings` (zéro appel Internet)."""

from __future__ import annotations

import logging
import re
from typing import Protocol

import httpx

from app.core.errors import ServiceUnavailableError
from app.modules.embeddings_client.schemas import (
    EmbeddingsHealth,
    EmbedInputType,
    InitiativeEmbeddingPair,
)

logger = logging.getLogger(__name__)

_WHITESPACE_RE = re.compile(r"\s+")


def clean_text_for_embedding(text: str, max_chars: int = 4000) -> str:
    """Nettoie les espaces superflus et borne la longueur sans altérer les acronymes."""
    cleaned = _WHITESPACE_RE.sub(" ", text).strip()
    if len(cleaned) > max_chars:
        return cleaned[:max_chars]
    return cleaned


class EmbeddingsPort(Protocol):
    """Port abstrait pour vectoriser un lot de textes (facilite les tests unitaires)."""

    expected_dimension: int

    async def health(self) -> EmbeddingsHealth: ...

    async def embed_texts(
        self, texts: list[str], input_type: EmbedInputType = "passage"
    ) -> list[list[float]]: ...

    async def embed_one(self, text: str, input_type: EmbedInputType = "passage") -> list[float]: ...


class HttpEmbeddingsClient:
    """Client HTTP vers le service interne `embeddings` sur le réseau Docker isolé."""

    def __init__(
        self,
        base_url: str,
        expected_dimension: int,
        timeout_seconds: float = 15.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.expected_dimension = expected_dimension
        self._timeout = timeout_seconds

    async def health(self) -> EmbeddingsHealth:
        try:
            async with httpx.AsyncClient(timeout=min(self._timeout, 5.0)) as client:
                resp = await client.get(f"{self._base_url}/health")
                resp.raise_for_status()
                return EmbeddingsHealth.model_validate(resp.json())
        except Exception as exc:
            logger.warning(
                "Service embeddings indisponible lors du healthcheck",
                extra={"structured": {"error_type": type(exc).__name__}},
            )
            raise ServiceUnavailableError(
                "Le service local d'embeddings est indisponible."
            ) from exc

    async def embed_texts(
        self, texts: list[str], input_type: EmbedInputType = "passage"
    ) -> list[list[float]]:
        if not texts:
            return []
        prepared = [clean_text_for_embedding(t) or " " for t in texts]
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    f"{self._base_url}/embed",
                    json={"texts": prepared, "input_type": input_type},
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            logger.error(
                "Échec d'appel au service local d'embeddings",
                extra={"structured": {"error_type": type(exc).__name__, "batch_size": len(texts)}},
            )
            raise ServiceUnavailableError(
                "Impossible de calculer les vecteurs localement pour le moment."
            ) from exc

        vectors: list[list[float]] = data["embeddings"]
        for vec in vectors:
            if len(vec) != self.expected_dimension:
                raise ServiceUnavailableError(
                    f"Dimension vectorielle incohérente (attendu {self.expected_dimension}, "
                    f"reçu {len(vec)}). Vérifiez build.yaml."
                )
        return vectors

    async def embed_one(self, text: str, input_type: EmbedInputType = "passage") -> list[float]:
        return (await self.embed_texts([text], input_type=input_type))[0]


class LocalHashEmbeddingsClient:
    """Client déterministe en mémoire (tests / seed offline sans conteneur embeddings)."""

    def __init__(self, expected_dimension: int = 384) -> None:
        self.expected_dimension = expected_dimension

    async def health(self) -> EmbeddingsHealth:
        return EmbeddingsHealth(
            status="ok",
            provider="hash_local",
            model="local-ngram-hash-v1",
            dimension=self.expected_dimension,
            offline_enforced=True,
        )

    async def embed_texts(
        self, texts: list[str], input_type: EmbedInputType = "passage"
    ) -> list[list[float]]:
        from embeddings_server.providers import compute_hash_embedding

        _ = input_type
        return [
            compute_hash_embedding(clean_text_for_embedding(t), self.expected_dimension)
            for t in texts
        ]

    async def embed_one(self, text: str, input_type: EmbedInputType = "passage") -> list[float]:
        return (await self.embed_texts([text], input_type=input_type))[0]


async def compute_initiative_embeddings(
    client: EmbeddingsPort,
    *,
    visibility: str,
    title: str,
    public_summary: str,
    full_description: str | None,
) -> InitiativeEmbeddingPair:
    """Calcule `public_embedding` et `private_embedding` en respectant strictement l'ACL.

    - `public`       : indexe tout dans `public_embedding`, `private_embedding = None`.
    - `summary_only` : indexe UNIQUEMENT `title + public_summary` dans `public_embedding` ;
                       indexe `title + public_summary + full_description` dans `private_embedding`.
    - `restricted`   : `public_embedding = None` (zéro vecteur public) ;
                       indexe tout dans `private_embedding`.
    """
    full_text = " ".join(part for part in (title, public_summary, full_description or "") if part)
    summary_text = f"{title}. {public_summary}".strip()

    if visibility == "public":
        pub_vec = await client.embed_one(full_text, input_type="passage")
        return InitiativeEmbeddingPair(public_embedding=pub_vec, private_embedding=None)

    if visibility == "summary_only":
        pub_vec, priv_vec = await client.embed_texts(
            [summary_text, full_text], input_type="passage"
        )
        return InitiativeEmbeddingPair(public_embedding=pub_vec, private_embedding=priv_vec)

    if visibility == "restricted":
        priv_vec = await client.embed_one(full_text, input_type="passage")
        return InitiativeEmbeddingPair(public_embedding=None, private_embedding=priv_vec)

    raise ValueError(f"Niveau de visibilité inconnu : {visibility}")
