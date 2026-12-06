"""Tests unitaires de séparation des vecteurs, hash_local, ponts contact et logs sûrs."""

from __future__ import annotations

import json
import logging
import math

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.exc import ProgrammingError

from app.core.config_runtime import RuntimeConfig
from app.core.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
    register_exception_handlers,
)
from app.core.logging import SafeJsonFormatter
from app.modules.connectors.services import build_contextualized_contact
from app.modules.embeddings_client.services import (
    HttpEmbeddingsClient,
    LocalHashEmbeddingsClient,
    clean_text_for_embedding,
    compute_initiative_embeddings,
)


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


async def test_hash_local_embedding_properties() -> None:
    client = LocalHashEmbeddingsClient(expected_dimension=384)
    v_a, v_same, v_dup, v_syn, v_other = await client.embed_texts(
        [
            "Plateforme automatisée de génération SBOM CycloneDX offline dans GitLab CI",
            "Plateforme automatisée de génération SBOM CycloneDX offline dans GitLab CI",
            "Plateforme automatisée génération SBOM CycloneDX offline GitLab CI interne",
            "Outil automatisé de génération SBOM CycloneDX hors-ligne GitLab CI",
            "Analyse juridique des contrats de bail immobilier tertiaire à Lyon",
        ]
    )
    assert len(v_a) == 384
    assert pytest.approx(math.sqrt(sum(x * x for x in v_a)), abs=1e-5) == 1.0
    assert pytest.approx(_cosine(v_a, v_same), abs=1e-5) == 1.0
    assert _cosine(v_a, v_dup) > 0.85
    assert _cosine(v_a, v_syn) > 0.60
    assert _cosine(v_a, v_other) < 0.25


async def test_initiative_embedding_split_prevents_summary_only_leak() -> None:
    client = LocalHashEmbeddingsClient(expected_dimension=384)

    restricted = await compute_initiative_embeddings(
        client,
        visibility="restricted",
        title="Programme HELIOS",
        public_summary="Résumé classifié",
        full_description="Détail ORION-X7 VALKYRIE-88",
    )
    assert restricted.public_embedding is None
    assert restricted.private_embedding is not None

    pub = await compute_initiative_embeddings(
        client,
        visibility="public",
        title="Projet public",
        public_summary="Résumé public",
        full_description="Description publique",
    )
    assert pub.public_embedding is not None
    assert pub.private_embedding is None

    sum_a = await compute_initiative_embeddings(
        client,
        visibility="summary_only",
        title="Programme AETHER",
        public_summary="Calculateur modulaire basse consommation",
        full_description="SECRET ZIRCON-9 KESTREL-42",
    )
    sum_b = await compute_initiative_embeddings(
        client,
        visibility="summary_only",
        title="Programme AETHER",
        public_summary="Calculateur modulaire basse consommation",
        full_description="AUTRE SECRET COMPLETEMENT DIFFERENT X999",
    )
    # Le vecteur public d'un `summary_only` ne dépend JAMAIS de `full_description`
    assert sum_a.public_embedding == sum_b.public_embedding
    assert sum_a.private_embedding != sum_b.private_embedding


def test_contextualized_contact_respects_enabled_channels(
    runtime_config_dev: RuntimeConfig,
) -> None:
    contact = build_contextualized_contact(
        runtime_config_dev,
        target_name="Julien Mercier",
        target_email="julien.mercier@demo.local",
        requester_name="Claire Dubois",
        question_text="Comment renouveler un certificat mTLS ?",
        urgency_level="high",
        proof_labels=["Infrastructure à Clés Publiques (PKI)"],
    )
    assert "[Prioritaire]" in contact.subject
    assert "Bonjour Julien," in contact.message
    assert "PKI" in contact.message
    channels = [lnk.channel for lnk in contact.links]
    assert channels == runtime_config_dev.connectors.messaging.enabled_channels
    mailto = next(lnk for lnk in contact.links if lnk.channel == "mailto")
    assert mailto.url is not None and mailto.url.startswith("mailto:julien.mercier@demo.local")


def test_safe_json_formatter_redacts_sensitive_keys() -> None:
    formatter = SafeJsonFormatter()
    rec = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Audit",
        args=(),
        exc_info=None,
    )
    rec.structured = {
        "full_description": "TOP SECRET HELIOS",
        "email": "user@corp.local",
        "count": 3,
    }
    parsed = json.loads(formatter.format(rec))
    assert parsed["full_description"] == "[REDACTED]"
    assert parsed["email"] == "[REDACTED]"
    assert parsed["count"] == 3


async def test_embeddings_helpers_and_http_client(monkeypatch: pytest.MonkeyPatch) -> None:
    assert clean_text_for_embedding("  a   b\n\tc  ", max_chars=3) == "a b"

    local = LocalHashEmbeddingsClient(expected_dimension=384)
    health = await local.health()
    assert health.status == "ok" and health.offline_enforced is True

    with pytest.raises(ValueError, match="visibilité"):
        await compute_initiative_embeddings(
            local,
            visibility="unknown",
            title="T",
            public_summary="S",
            full_description=None,
        )

    def _make_transport(status_code: int, payload: object) -> httpx.MockTransport:
        def _handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code, json=payload)

        return httpx.MockTransport(_handler)

    real_async_client = httpx.AsyncClient
    client = HttpEmbeddingsClient("http://embeddings.local:8001/", expected_dimension=3)
    assert await client.embed_texts([]) == []

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: real_async_client(
            transport=_make_transport(
                200,
                {
                    "status": "ok",
                    "provider": "fastembed",
                    "model": "demo",
                    "dimension": 3,
                    "offline_enforced": True,
                },
            )
        ),
    )
    h = await client.health()
    assert h.dimension == 3

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: real_async_client(
            transport=_make_transport(200, {"embeddings": [[0.1, 0.2, 0.3]]})
        ),
    )
    vec = await client.embed_one("test")
    assert vec == [0.1, 0.2, 0.3]

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: real_async_client(
            transport=_make_transport(200, {"embeddings": [[0.1, 0.2]]})
        ),
    )
    with pytest.raises(ServiceUnavailableError, match="Dimension"):
        await client.embed_one("bad dim")

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: real_async_client(transport=_make_transport(503, {"detail": "down"})),
    )
    with pytest.raises(ServiceUnavailableError):
        await client.health()
    with pytest.raises(ServiceUnavailableError):
        await client.embed_one("down")


async def test_error_handlers_map_domain_exceptions() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/err/{kind}")
    async def _raise(kind: str) -> None:
        mapping = {
            "404": NotFoundError(),
            "403": ForbiddenError(),
            "401": UnauthorizedError(),
            "409": ConflictError("Conflit"),
            "503": ServiceUnavailableError(),
        }
        raise mapping[kind]

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        for code in ("404", "403", "401", "409", "503"):
            resp = await client.get(f"/err/{code}")
            assert resp.status_code == int(code)
            assert "error" in resp.json()


async def test_programming_error_schema_drift_returns_503() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    class _FakePgError(Exception):
        def __init__(self, sqlstate: str) -> None:
            super().__init__(f"pg error {sqlstate}")
            self.sqlstate = sqlstate

    @app.get("/drift/{state}")
    async def _drift(state: str) -> None:
        raise ProgrammingError("SELECT 1", {}, _FakePgError(state))

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        for state in ("42703", "42P01"):
            resp = await client.get(f"/drift/{state}")
            assert resp.status_code == 503
            body = resp.json()
            assert body["error"]["code"] == "database_schema_outdated"
            assert "make migrate" in body["error"]["message"]

        syntax = await client.get("/drift/42601")
        assert syntax.status_code == 500
