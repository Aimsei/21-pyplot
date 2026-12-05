"""Tests du client d'embeddings hash local (CI hors-ligne)."""

from __future__ import annotations

import asyncio

from app.modules.embeddings_client.services import LocalHashEmbeddingsClient


def test_local_hash_embedding_dimension() -> None:
    client = LocalHashEmbeddingsClient(expected_dimension=384)
    vec = asyncio.run(client.embed_one("cryptographie post-quantique"))
    assert len(vec) == 384


def test_local_hash_embedding_normalized() -> None:
    client = LocalHashEmbeddingsClient(expected_dimension=384)
    vec = asyncio.run(client.embed_one("test"))
    norm = sum(v * v for v in vec) ** 0.5
    assert abs(norm - 1.0) < 0.01


def test_local_hash_deterministic() -> None:
    client = LocalHashEmbeddingsClient(expected_dimension=384)
    a = asyncio.run(client.embed_one("même texte"))
    b = asyncio.run(client.embed_one("même texte"))
    assert a == b
