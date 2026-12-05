"""
Service embeddings_client — client HTTP vers le service d'embeddings local (air-gapped).
"""

from __future__ import annotations

import asyncio
import os
from collections import deque
from dataclasses import dataclass, field

import httpx

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class EmbeddingJob:
    text: str
    is_private: bool = False
    callback: object | None = None


@dataclass
class EmbeddingQueue:
    """File d'indexation asynchrone avec gestion de la saturation."""

    _queue: deque[EmbeddingJob] = field(default_factory=deque)
    _processing: bool = False
    max_retries: int = 3

    def enqueue(self, job: EmbeddingJob) -> None:
        self._queue.append(job)
        if not self._processing:
            asyncio.create_task(self._process())

    async def _process(self) -> None:
        self._processing = True
        while self._queue:
            job = self._queue.popleft()
            try:
                await embed_text(job.text, is_private=job.is_private)
            except Exception as exc:
                logger.error("embedding_job_failed", error=str(exc), text_preview=job.text[:50])
        self._processing = False


_queue = EmbeddingQueue()


def get_embeddings_url() -> str:
    host = os.environ.get("EMBEDDINGS_HOST", "embeddings")
    port = os.environ.get("EMBEDDINGS_PORT", "8080")
    return f"http://{host}:{port}"


def prepare_text(text: str, is_private: bool = False) -> str:
    """Nettoie le texte avant vectorisation.

    Pour les contenus privés (projets sensibles), applique un traitement séparé
    pour garantir la séparation public_embedding / private_embedding.
    """
    cleaned = " ".join(text.split())  # Normalise les espaces
    if is_private:
        # En environnement réel : tronquer ou hasher les parties classifiées
        cleaned = cleaned[:2000]
    return cleaned


async def embed_text(text: str, is_private: bool = False) -> list[float]:
    """Vectorise un texte via le conteneur d'embeddings local.

    Aucun appel Internet — le service est sur le réseau Docker interne.
    """
    cleaned = prepare_text(text, is_private=is_private)
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{get_embeddings_url()}/embed",
                json={"text": cleaned, "is_private": is_private},
            )
            response.raise_for_status()
            data = response.json()
            return data["embedding"]
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 503:
                logger.warning("embeddings_service_saturated", retry_after=5)
                await asyncio.sleep(5)
                raise
            raise


async def embed_batch(texts: list[str]) -> list[list[float]]:
    """Vectorise un lot de textes (pour indexation massive)."""
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{get_embeddings_url()}/embed/batch",
            json={"texts": [prepare_text(t) for t in texts]},
        )
        response.raise_for_status()
        return response.json()["embeddings"]


def enqueue_embedding(text: str, is_private: bool = False) -> None:
    """Ajoute un texte à la file d'indexation asynchrone."""
    _queue.enqueue(EmbeddingJob(text=text, is_private=is_private))
