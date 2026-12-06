"""Suite d'intégration PostgreSQL + pgvector : isolation ACL stricte, scoring, RGPD et API.

Priorité absolue (architecture_code_repo.md §7) : vérifie qu'un utilisateur non habilité
ne peut ni lire, ni retrouver par similarité sémantique, ni filtrer lexicalement, ni
déduire l'existence d'un projet `restricted` ou la `full_description` d'un `summary_only`.

Exécutée automatiquement lorsque `TEST_DATABASE_URL` est défini (ex: stack Docker).
"""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig
from app.core.settings import EnvSettings
from app.db.seed import _uid, seed_database
from app.db.session import create_engine_and_sessionmaker
from app.main import create_app
from app.modules.embeddings_client.services import LocalHashEmbeddingsClient
from app.modules.initiatives.models import Initiative
from app.modules.shield_fairness.models import Solicitation

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL non défini (lancer avec PostgreSQL + pgvector actif).",
)


@pytest.fixture
async def seeded_client(
    build_config_light: BuildConfig,
    runtime_config_dev: RuntimeConfig,
) -> AsyncIterator[tuple[httpx.AsyncClient, str]]:
    db_url = os.environ["TEST_DATABASE_URL"]
    emb = LocalHashEmbeddingsClient(expected_dimension=build_config_light.embedding.dimension)
    engine, factory = create_engine_and_sessionmaker(db_url)
    async with factory() as session:
        await seed_database(session, emb, build_config_light, runtime_config_dev)
    await engine.dispose()

    env = EnvSettings(database_url=db_url)
    app = create_app(
        env_settings=env,
        build_config=build_config_light,
        runtime_config=runtime_config_dev,
        embeddings_client=emb,
        enable_scheduler=False,
    )
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client, db_url


async def test_db_rejects_restricted_public_embedding_and_paternity_change(
    seeded_client: tuple[httpx.AsyncClient, str],
    build_config_light: BuildConfig,
) -> None:
    _, db_url = seeded_client
    engine, factory = create_engine_and_sessionmaker(db_url)
    try:
        async with factory() as session:
            bad = Initiative(
                id=uuid.uuid4(),
                title="Illegal restricted",
                public_summary="Should fail",
                public_embedding=[0.01] * build_config_light.embedding.dimension,
                private_embedding=[0.01] * build_config_light.embedding.dimension,
                visibility="restricted",
                allowed_group_ids=[_uid("grp:GRP_PROG_HELIOS")],
                status="idea",
                department_id=_uid("dept:CYBER"),
                created_by=_uid("user:marc"),
            )
            session.add(bad)
            with pytest.raises(IntegrityError):
                await session.flush()
            await session.rollback()

            # Paternité immuable par trigger PostgreSQL
            with pytest.raises(DBAPIError):
                await session.execute(
                    text("UPDATE initiatives SET created_by = :other WHERE id = :iid"),
                    {"other": _uid("user:lucas"), "iid": _uid("init:init_sbom")},
                )
            await session.rollback()
    finally:
        await engine.dispose()


async def test_acl_isolation_restricted_and_summary_only(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, _ = seeded_client
    claire_h = {"X-Dev-User-Email": "claire.dubois@demo.local"}  # GRP_ALL uniquement
    marc_h = {"X-Dev-User-Email": "marc.delacroix@demo.local"}  # GRP_PROG_HELIOS
    thomas_h = {"X-Dev-User-Email": "thomas.leroy@demo.local"}  # GRP_PROG_AETHER

    helios_id = str(_uid("init:init_helios"))
    aether_id = str(_uid("init:init_aether"))
    cobalt_id = str(_uid("init:init_export_nda"))

    # 1. Liste : Claire ne voit aucun `restricted`, et `AETHER` a full_description=None
    res_list = await client.get("/api/v1/initiatives", headers=claire_h)
    assert res_list.status_code == 200
    items = res_list.json()
    ids = {it["id"] for it in items}
    assert helios_id not in ids
    assert cobalt_id not in ids
    assert aether_id in ids
    aether = next(it for it in items if it["id"] == aether_id)
    assert aether["full_description"] is None
    assert aether["is_summary_redacted"] is True

    # 2. Lecture directe `restricted` -> 404 (zéro fuite d'existence, pas 403)
    res_404 = await client.get(f"/api/v1/initiatives/{helios_id}", headers=claire_h)
    assert res_404.status_code == 404

    # 3. Recherche texte sur mot-clé secret dans `summary_only.full_description` -> 0 résultat
    res_q_secret = await client.get(
        "/api/v1/initiatives", params={"q": "ZIRCON-9"}, headers=claire_h
    )
    assert res_q_secret.status_code == 200
    assert res_q_secret.json() == []

    # Mais Thomas (habilité AETHER) le retrouve et voit `full_description`
    res_q_thomas = await client.get(
        "/api/v1/initiatives", params={"q": "ZIRCON-9"}, headers=thomas_h
    )
    assert res_q_thomas.status_code == 200
    assert any(
        it["id"] == aether_id and "ZIRCON-9" in (it["full_description"] or "")
        for it in res_q_thomas.json()
    )

    # 4. Détection doublons/synergies temps réel : Claire ne voit JAMAIS HELIOS
    sim_claire = await client.post(
        "/api/v1/initiatives/check-similarity",
        headers=claire_h,
        json={
            "title": "Programme HELIOS — Chiffrement satellite ORION-X7",
            "public_summary": "Système de chiffrement souverain classifié ORION-X7 VALKYRIE-88 ML-KEM-1024",
        },
    )
    assert sim_claire.status_code == 200
    all_claire_matches = sim_claire.json()["duplicates"] + sim_claire.json()["synergies"]
    assert all(m["initiative_id"] != helios_id for m in all_claire_matches)

    # Mais Marc (habilité HELIOS) détecte le doublon > 0.85 !
    sim_marc = await client.post(
        "/api/v1/initiatives/check-similarity",
        headers=marc_h,
        json={
            "title": "Programme HELIOS — Chiffrement satellite ORION-X7",
            "public_summary": "Système de chiffrement souverain classifié pour liaisons satellitaires tactiques ORION-X7.",
            "full_description": "CLASSIFIÉ HELIOS : implémentation hybride ML-KEM-1024 et AES-256-GCM sur carte HSM durcie radiations VALKYRIE-88 pour le compte DGA.",
        },
    )
    assert sim_marc.status_code == 200
    assert any(m["initiative_id"] == helios_id for m in sim_marc.json()["duplicates"])

    # 5. Compétence visible / Projet invisible : Claire cherche PQC -> trouve Marc SANS HELIOS
    ask_pqc = await client.post(
        "/api/v1/search/ask",
        headers=claire_h,
        json={"query": "Cryptographie post-quantique ML-KEM PQC Python"},
    )
    assert ask_pqc.status_code == 200
    experts = ask_pqc.json()["experts"]
    marc_rec = next((e for e in experts if e["email"] == "marc.delacroix@demo.local"), None)
    assert marc_rec is not None
    raw_payload = ask_pqc.text
    assert "HELIOS" not in raw_payload
    assert "ORION-X7" not in raw_payload
    assert "VALKYRIE-88" not in raw_payload


async def test_smoothing_and_hidden_skills_in_search(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, _ = seeded_client
    res = await client.post(
        "/api/v1/search/ask",
        headers={"X-Dev-User-Email": "claire.dubois@demo.local"},
        json={"query": "renouvellement certificat PKI HSM mTLS Kubernetes"},
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["similar_questions"]) >= 1
    experts = data["experts"]
    nadia = next((e for e in experts if e["email"] == "nadia.benali@demo.local"), None)
    julien = next((e for e in experts if e["email"] == "julien.mercier@demo.local"), None)
    assert nadia is not None and julien is not None
    assert nadia["shield"]["is_heavily_solicited"] is True
    assert "Très sollicité cette semaine" in nadia["shield"]["badges"]
    assert nadia["shield"]["combined_multiplier"] < julien["shield"]["combined_multiplier"]
    assert julien["score"] > nadia["score"]

    # Compétence masquée (`scada` sur Claire) exclue du matching
    res_scada = await client.post(
        "/api/v1/search/ask",
        headers={"X-Dev-User-Email": "karim.hadj@demo.local"},
        json={"query": "sécurité réseau industriel OT SCADA Modbus"},
    )
    assert res_scada.status_code == 200
    claire_rec = next(
        (e for e in res_scada.json()["experts"] if e["email"] == "claire.dubois@demo.local"),
        None,
    )
    if claire_rec is not None:
        assert all("SCADA" not in ev["label"] for ev in claire_rec["evidence"])


async def test_urgency_rerouting_resolve_and_roles(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, _ = seeded_client
    # Stagiaire bloqué pour envoyer urgence au directeur
    denied = await client.post(
        "/api/v1/questions",
        headers={"X-Dev-User-Email": "lucas.martin@demo.local"},
        json={
            "question_text": "Besoin urgent d'arbitrage sur le planning stagiaire",
            "target_user_id": str(_uid("user:director")),
            "urgency_level": "high",
            "channel": "copy",
        },
    )
    assert denied.status_code == 403

    # Salariée non manager bloquée sur /manager et /admin
    assert (
        await client.get(
            "/api/v1/manager/pending-ideas",
            headers={"X-Dev-User-Email": "claire.dubois@demo.local"},
        )
    ).status_code == 403

    # Création question + rerouting par l'expert + clôture réservée à l'auteur
    created = await client.post(
        "/api/v1/questions",
        headers={"X-Dev-User-Email": "claire.dubois@demo.local"},
        json={
            "question_text": "Comment configurer l'export SBOM CycloneDX dans un pipeline offline ?",
            "target_user_id": str(_uid("user:elise")),
            "urgency_level": "normal",
            "channel": "teams",
            "is_temporary": True,
        },
    )
    assert created.status_code == 201
    qid = created.json()["id"]

    # L'expert ne peut PAS remplir le compte-rendu de clôture
    bad_resolve = await client.post(
        f"/api/v1/questions/{qid}/resolve",
        headers={"X-Dev-User-Email": "elise.girard@demo.local"},
        json={"status": "resolved", "resolution_notes": "Interdit pour l'expert"},
    )
    assert bad_resolve.status_code == 403

    # Mais l'expert PEUT rediriger vers Karim
    rerouted = await client.post(
        f"/api/v1/questions/{qid}/reroute",
        headers={"X-Dev-User-Email": "elise.girard@demo.local"},
        json={
            "to_user_id": str(_uid("user:karim")),
            "reason": "Karim gère les templates GitLab CI",
        },
    )
    assert rerouted.status_code == 200
    assert rerouted.json()["final_referent_id"] == str(_uid("user:karim"))
    assert len(rerouted.json()["reroutes"]) == 1

    # Claire (auteur) clôture avec compte-rendu libre
    resolved = await client.post(
        f"/api/v1/questions/{qid}/resolve",
        headers={"X-Dev-User-Email": "claire.dubois@demo.local"},
        json={
            "status": "resolved",
            "resolution_notes": "Template sbom-offline.yml ajouté, pipeline vert.",
            "resolution_links": ["https://gitlab.internal.demo/mr/99"],
        },
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"


async def test_runtime_workflow_toggle_and_gdpr_purge(
    seeded_client: tuple[httpx.AsyncClient, str],
    build_config_light: BuildConfig,
    runtime_config_dev: RuntimeConfig,
) -> None:
    client, db_url = seeded_client
    # Avec manager_validation_required=True : l'idée de Claire part en `pending_validation`
    idea_pending = await client.post(
        "/api/v1/initiatives",
        headers={"X-Dev-User-Email": "claire.dubois@demo.local"},
        json={
            "title": "Test workflow validation manager obligatoire",
            "public_summary": "Idée de test vérifiant le routage en file manager via runtime.yaml.",
            "status": "idea",
        },
    )
    assert idea_pending.status_code == 201
    assert idea_pending.json()["status"] == "pending_validation"

    # Sans rebuild : toggle manager_validation_required=False -> publiée directement en `idea`
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["initiatives"]["manager_validation_required"] = False
    open_cfg = RuntimeConfig.model_validate(raw)
    emb = LocalHashEmbeddingsClient(expected_dimension=build_config_light.embedding.dimension)
    open_app = create_app(
        env_settings=EnvSettings(database_url=db_url),
        build_config=build_config_light,
        runtime_config=open_cfg,
        embeddings_client=emb,
        enable_scheduler=False,
    )
    async with (
        open_app.router.lifespan_context(open_app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=open_app), base_url="http://testserver"
        ) as open_client,
    ):
        idea_open = await open_client.post(
            "/api/v1/initiatives",
            headers={"X-Dev-User-Email": "claire.dubois@demo.local"},
            json={
                "title": "Test workflow base ouverte sans validation",
                "public_summary": "Idée publiée directement sans rebuild grâce à runtime.yaml.",
                "status": "idea",
            },
        )
        assert idea_open.status_code == 201
        assert idea_open.json()["status"] == "idea"

    # Purge RGPD 30j : manager interdit (403), admin autorisé (200)
    assert (
        await client.post(
            "/api/v1/admin/jobs/purge-gdpr",
            headers={"X-Dev-User-Email": "helene.garnier@demo.local"},
        )
    ).status_code == 403

    # Insérer une vieille sollicitation de 40j et vérifier son anonymisation
    old_id = uuid.uuid4()
    engine, factory = create_engine_and_sessionmaker(db_url)
    try:
        async with factory() as session:
            session.add(
                Solicitation(
                    id=old_id,
                    requester_id=_uid("user:claire"),
                    target_user_id=_uid("user:julien"),
                    requester_department_id=_uid("dept:DATA"),
                    target_department_id=_uid("dept:CYBER"),
                    urgency_level="normal",
                    channel="copy",
                    status="resolved",
                    created_at=datetime.now(UTC) - timedelta(days=40),
                )
            )
            await session.commit()

        purge_res = await client.post(
            "/api/v1/admin/jobs/purge-gdpr",
            headers={"X-Dev-User-Email": "admin@demo.local"},
        )
        assert purge_res.status_code == 200
        assert purge_res.json()["anonymized_solicitations_count"] >= 1

        async with factory() as session:
            purged = await session.scalar(select(Solicitation).where(Solicitation.id == old_id))
            assert purged is not None
            assert purged.requester_id is None
            assert purged.target_user_id is None
            assert purged.anonymized_at is not None
            # Les départements sont conservés pour le graphe anonymisé Phase 3
            assert purged.requester_department_id == _uid("dept:DATA")
            assert purged.target_department_id == _uid("dept:CYBER")
    finally:
        await engine.dispose()


async def test_handover_kit_respects_acl_and_merge_preserves_paternity(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, _ = seeded_client
    # Olivier (manager EMBED, PAS membre de GRP_CERTIF_NDA) demande le kit d'Antoine
    hk = await client.get(
        f"/api/v1/manager/handover/{_uid('user:antoine')}",
        headers={"X-Dev-User-Email": "olivier.chevalier@demo.local"},
    )
    assert hk.status_code == 200
    assert "COBALT-55" not in hk.text
    assert any("HIL" in it["title"] for it in hk.json()["initiatives"])
    assert len(hk.json()["suggested_successors"]) >= 1

    # Fusion : Lucas crée une idée et le manager la fusionne dans init_pred_maint
    src = await client.post(
        "/api/v1/initiatives",
        headers={"X-Dev-User-Email": "lucas.martin@demo.local"},
        json={
            "title": "Idée test fusion capteurs vibratoires",
            "public_summary": "Idée à fusionner pour vérifier la conservation du co-initiateur.",
            "status": "idea",
        },
    )
    assert src.status_code == 201
    src_id = src.json()["id"]
    target_id = str(_uid("init:init_pred_maint"))
    merged = await client.post(
        f"/api/v1/initiatives/{src_id}/merge",
        headers={"X-Dev-User-Email": "valerie.renaud@demo.local"},
        json={"target_initiative_id": target_id, "notes": "Regroupement Data"},
    )
    assert merged.status_code == 200
    assert "Lucas Martin" in merged.json()["co_initiators"]
    assert any(lnk["link_type"] == "merged_into" for lnk in merged.json()["links"])
