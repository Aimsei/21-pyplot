"""Suite d'intégration PostgreSQL + pgvector : isolation ACL stricte, scoring, RGPD et API.

Priorité absolue (architecture_code_repo.md §7) : vérifie qu'un utilisateur non habilité
ne peut ni lire, ni retrouver par similarité sémantique, ni filtrer lexicalement, ni
déduire l'existence d'un projet `restricted` ou la `full_description` d'un `summary_only`.

Exécutée automatiquement lorsque `TEST_DATABASE_URL` est défini (ex: stack Docker).
"""

from __future__ import annotations

import json
import os
import uuid
from collections.abc import AsyncIterator
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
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
from app.modules.questions_rerouting.models import Question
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
    assert aether["allowed_group_codes"] == []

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
        it["id"] == aether_id
        and "ZIRCON-9" in (it["full_description"] or "")
        and "GRP_PROG_AETHER" in it["allowed_group_codes"]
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


async def test_manager_cannot_escalate_to_admin_or_grant_unowned_group(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, _ = seeded_client
    # Olivier est manager EMBED (GRP_ALL + GRP_PROG_AETHER, PAS GRP_PROG_HELIOS)
    olivier_h = {"X-Dev-User-Email": "olivier.chevalier@demo.local"}
    admin_h = {"X-Dev-User-Email": "admin@demo.local"}
    grp_all = str(_uid("grp:GRP_ALL"))
    grp_helios = str(_uid("grp:GRP_PROG_HELIOS"))

    # 1. Impossible d'onboarder un admin ou director
    res_admin = await client.post(
        "/api/v1/manager/users",
        headers=olivier_h,
        json={
            "email": "evil.admin@demo.local",
            "full_name": "Evil Admin",
            "role": "admin",
            "hierarchy_level": 6,
            "department_id": str(_uid("dept:EMBED")),
        },
    )
    assert res_admin.status_code == 403

    # 2. Impossible d'attribuer un niveau > au sien (olivier = 4)
    res_lvl = await client.patch(
        f"/api/v1/manager/users/{_uid('user:claire')}/assignment",
        headers=olivier_h,
        json={"hierarchy_level": 6},
    )
    assert res_lvl.status_code == 403

    # 3. Impossible d'attribuer un groupe non détenu (GRP_PROG_HELIOS)
    res_grp = await client.patch(
        f"/api/v1/manager/users/{_uid('user:claire')}/assignment",
        headers=olivier_h,
        json={"group_ids": [grp_all, grp_helios]},
    )
    assert res_grp.status_code == 403

    # 4. Auto-modification de ses propres privilèges bloquée
    res_self = await client.patch(
        f"/api/v1/manager/users/{_uid('user:mgr_embed')}/assignment",
        headers=olivier_h,
        json={"group_ids": [grp_all]},
    )
    assert res_self.status_code == 403

    # 5. Impossible de modifier un compte admin
    res_edit_admin = await client.patch(
        f"/api/v1/manager/users/{_uid('user:admin')}/assignment",
        headers=olivier_h,
        json={"role": "employee"},
    )
    assert res_edit_admin.status_code == 403

    # 6. Modifier les groupes visibles de Marc ne supprime PAS son habilitation cachée HELIOS
    res_marc_upd = await client.patch(
        f"/api/v1/manager/users/{_uid('user:marc')}/assignment",
        headers=olivier_h,
        json={"group_ids": [grp_all]},
    )
    assert res_marc_upd.status_code == 200
    assert "GRP_PROG_HELIOS" not in res_marc_upd.json()["group_codes"]
    marc_helios = await client.get(
        f"/api/v1/initiatives/{_uid('init:init_helios')}",
        headers={"X-Dev-User-Email": "marc.delacroix@demo.local"},
    )
    assert marc_helios.status_code == 200

    # 7. Admin : UUID de groupe inexistant -> 400 propre (pas 500)
    res_bad_gid = await client.patch(
        f"/api/v1/manager/users/{_uid('user:claire')}/assignment",
        headers=admin_h,
        json={"group_ids": [str(uuid.uuid4())]},
    )
    assert res_bad_gid.status_code == 400


async def test_non_cleared_user_cannot_enumerate_restricted_security_groups(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, _ = seeded_client
    claire_groups = await client.get(
        "/api/v1/security-groups",
        headers={"X-Dev-User-Email": "claire.dubois@demo.local"},
    )
    assert claire_groups.status_code == 200
    assert [g["code"] for g in claire_groups.json()] == ["GRP_ALL"]

    olivier_h = {"X-Dev-User-Email": "olivier.chevalier@demo.local"}
    olivier_groups = await client.get("/api/v1/security-groups", headers=olivier_h)
    assert olivier_groups.status_code == 200
    olivier_codes = {g["code"] for g in olivier_groups.json()}
    assert "GRP_PROG_HELIOS" not in olivier_codes
    assert "GRP_PROG_AETHER" in olivier_codes

    # L'annuaire manager ne divulgue pas non plus GRP_PROG_HELIOS à Olivier
    olivier_dir = await client.get("/api/v1/users/directory", headers=olivier_h)
    assert olivier_dir.status_code == 200
    assert "GRP_PROG_HELIOS" not in olivier_dir.text

    # Admin voit tous les groupes
    admin_groups = await client.get(
        "/api/v1/security-groups",
        headers={"X-Dev-User-Email": "admin@demo.local"},
    )
    assert admin_groups.status_code == 200
    assert "GRP_PROG_HELIOS" in {g["code"] for g in admin_groups.json()}


async def test_author_cannot_bypass_pending_validation_via_patch(
    seeded_client: tuple[httpx.AsyncClient, str],
    build_config_light: BuildConfig,
    runtime_config_dev: RuntimeConfig,
) -> None:
    client, db_url = seeded_client
    claire_h = {"X-Dev-User-Email": "claire.dubois@demo.local"}
    lucas_h = {"X-Dev-User-Email": "lucas.martin@demo.local"}
    helene_h = {"X-Dev-User-Email": "helene.garnier@demo.local"}
    olivier_h = {"X-Dev-User-Email": "olivier.chevalier@demo.local"}

    # 1. Non-manager ne peut pas créer directement un projet `deployed`
    bad_create = await client.post(
        "/api/v1/initiatives",
        headers=claire_h,
        json={
            "title": "Tentative lancement direct sans validation",
            "public_summary": "Un salarié ne doit pas pouvoir créer directement un projet déployé.",
            "status": "deployed",
        },
    )
    assert bad_create.status_code == 403

    # 2. Skill UUID inconnu -> 400 propre
    bad_skill = await client.post(
        "/api/v1/initiatives",
        headers=claire_h,
        json={
            "title": "Idée avec compétence inconnue",
            "public_summary": "Vérification du retour HTTP 400 sur skill_id inexistant.",
            "status": "idea",
            "skill_ids": [str(uuid.uuid4())],
        },
    )
    assert bad_skill.status_code == 400

    # 3. Claire crée une idée -> `pending_validation`
    created = await client.post(
        "/api/v1/initiatives",
        headers=claire_h,
        json={
            "title": "Idée en attente garde-fou PATCH",
            "public_summary": "Vérifie qu'un auteur ne peut pas s'auto-valider via PATCH.",
            "status": "idea",
        },
    )
    assert created.status_code == 201
    iid = created.json()["id"]
    assert created.json()["status"] == "pending_validation"

    # 4. PATCH par Claire vers `deployed` ou `idea` -> 403
    assert (
        await client.patch(f"/api/v1/initiatives/{iid}", headers=claire_h, json={"status": "idea"})
    ).status_code == 403
    assert (
        await client.patch(
            f"/api/v1/initiatives/{iid}", headers=claire_h, json={"status": "deployed"}
        )
    ).status_code == 403

    # 5. Lucas (tiers non-manager) ne voit PAS l'idée pending_validation de Claire (liste ni détail)
    lucas_list = await client.get("/api/v1/initiatives", headers=lucas_h)
    assert all(it["id"] != iid for it in lucas_list.json())
    assert (await client.get(f"/api/v1/initiatives/{iid}", headers=lucas_h)).status_code == 404

    # Mais Claire la voit bien dans sa liste
    claire_list = await client.get("/api/v1/initiatives", headers=claire_h)
    assert any(it["id"] == iid for it in claire_list.json())

    # 6. Manager non habilité AETHER ne peut pas écraser `full_description` de summary_only
    aether_id = str(_uid("init:init_aether"))
    assert (
        await client.patch(
            f"/api/v1/initiatives/{aether_id}",
            headers=helene_h,
            json={"full_description": "Écrasement non autorisé"},
        )
    ).status_code == 403

    # 7. Validation manager d'une initiative NON `pending_validation` -> 409 Conflict
    assert (
        await client.post(
            f"/api/v1/manager/initiatives/{_uid('init:init_sbom')}/decision",
            headers=helene_h,
            json={"decision": "approve_scoping"},
        )
    ).status_code == 409

    # 8. Option runtime `restrict_validation_to_same_department=True` bloque manager autre dept
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["initiatives"]["restrict_validation_to_same_department"] = True
    dept_cfg = RuntimeConfig.model_validate(raw)
    emb = LocalHashEmbeddingsClient(expected_dimension=build_config_light.embedding.dimension)
    dept_app = create_app(
        env_settings=EnvSettings(database_url=db_url),
        build_config=build_config_light,
        runtime_config=dept_cfg,
        embeddings_client=emb,
        enable_scheduler=False,
    )
    async with (
        dept_app.router.lifespan_context(dept_app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=dept_app), base_url="http://testserver"
        ) as dept_client,
    ):
        # Idée de Claire (dept DATA) : Olivier (EMBED) refusé (403), Valérie (DATA) acceptée (200)
        assert (
            await dept_client.post(
                f"/api/v1/manager/initiatives/{iid}/decision",
                headers=olivier_h,
                json={"decision": "approve_idea"},
            )
        ).status_code == 403
        assert (
            await dept_client.post(
                f"/api/v1/manager/initiatives/{iid}/decision",
                headers={"X-Dev-User-Email": "valerie.renaud@demo.local"},
                json={"decision": "approve_idea", "comment": "Validée DATA"},
            )
        ).status_code == 200


async def test_oidc_group_revocation_immediately_blocks_restricted_initiative(
    seeded_client: tuple[httpx.AsyncClient, str],
    build_config_light: BuildConfig,
    runtime_config_dev: RuntimeConfig,
) -> None:
    _, db_url = seeded_client
    ec_priv = ec.generate_private_key(ec.SECP256R1())
    ec_jwk = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(ec_priv.public_key()))
    ec_jwk["kid"] = "apix-ec-1"
    jwks_json = json.dumps({"keys": [ec_jwk]})

    raw = deepcopy(runtime_config_dev.model_dump())
    raw["auth"]["mode"] = "oidc"
    raw["auth"]["dev_default_user_email"] = None
    raw["auth"]["oidc"]["issuer_url"] = "https://sso.internal.demo/realms/apix"
    raw["auth"]["oidc"]["client_id"] = "apix-web"
    raw["auth"]["oidc"]["audience"] = "apix-web"
    raw["auth"]["oidc"]["groups_sync_mode"] = "authoritative"
    raw["auth"]["oidc"]["auto_provision_users"] = True
    oidc_cfg = RuntimeConfig.model_validate(raw)

    emb = LocalHashEmbeddingsClient(expected_dimension=build_config_light.embedding.dimension)
    oidc_app = create_app(
        env_settings=EnvSettings(database_url=db_url, oidc_jwks_json=jwks_json),
        build_config=build_config_light,
        runtime_config=oidc_cfg,
        embeddings_client=emb,
        enable_scheduler=False,
    )
    now = datetime.now(UTC)
    helios_id = str(_uid("init:init_helios"))

    def _sign(extra: dict[str, object]) -> dict[str, str]:
        claims = {
            "iss": "https://sso.internal.demo/realms/apix",
            "aud": "apix-web",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            **extra,
        }
        tok = jwt.encode(claims, ec_priv, algorithm="ES256", headers={"kid": "apix-ec-1"})
        return {"Authorization": f"Bearer {tok}"}

    async with (
        oidc_app.router.lifespan_context(oidc_app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=oidc_app), base_url="http://testserver"
        ) as oidc_client,
    ):
        # Marc possède GRP_PROG_HELIOS en base, mais son jeton AD ne le contient plus -> 404 !
        revoked_h = _sign(
            {"sub": "marc-sso", "email": "marc.delacroix@demo.local", "groups": ["GRP_ALL"]}
        )
        assert (
            await oidc_client.get(f"/api/v1/initiatives/{helios_id}", headers=revoked_h)
        ).status_code == 404

        # Avec GRP_PROG_HELIOS présent dans le jeton -> 200
        active_h = _sign(
            {
                "sub": "marc-sso",
                "email": "marc.delacroix@demo.local",
                "groups": ["GRP_ALL", "GRP_PROG_HELIOS"],
            }
        )
        assert (
            await oidc_client.get(f"/api/v1/initiatives/{helios_id}", headers=active_h)
        ).status_code == 200

        # Auto-provisioning SSO + role_claim pris en compte
        new_sso_h = _sign(
            {
                "sub": f"oidc-new-{uuid.uuid4()}",
                "email": f"new.sso.{uuid.uuid4().hex[:6]}@demo.local",
                "name": "Nouvelle Recrue SSO",
                "role": "manager",
                "groups": ["GRP_ALL"],
            }
        )
        me_res = await oidc_client.get("/api/v1/auth/me", headers=new_sso_h)
        assert me_res.status_code == 200
        assert me_res.json()["role"] == "manager"
        assert me_res.json()["is_manager_or_admin"] is True
        assert me_res.json()["group_codes"] == ["GRP_ALL"]


async def test_question_acl_and_ephemeral_privacy(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, db_url = seeded_client
    helene_h = {"X-Dev-User-Email": "helene.garnier@demo.local"}  # GRP_PROG_HELIOS
    marc_h = {"X-Dev-User-Email": "marc.delacroix@demo.local"}  # GRP_PROG_HELIOS
    olivier_h = {"X-Dev-User-Email": "olivier.chevalier@demo.local"}  # PAS HELIOS
    claire_h = {"X-Dev-User-Email": "claire.dubois@demo.local"}  # GRP_ALL uniquement
    lucas_h = {"X-Dev-User-Email": "lucas.martin@demo.local"}  # GRP_ALL uniquement
    julien_h = {"X-Dev-User-Email": "julien.mercier@demo.local"}
    grp_helios = str(_uid("grp:GRP_PROG_HELIOS"))

    # 1. Contrainte DB : question `restricted` sans groupe refusée
    engine, factory = create_engine_and_sessionmaker(db_url)
    try:
        async with factory() as session:
            session.add(
                Question(
                    id=uuid.uuid4(),
                    question_text="Question restreinte invalide sans groupe",
                    visibility="restricted",
                    allowed_group_ids=[],
                )
            )
            with pytest.raises(IntegrityError):
                await session.flush()
            await session.rollback()
    finally:
        await engine.dispose()

    # 2. Envoi d'une question restreinte HELIOS vers une cible non habilitée (Claire) -> 403
    bad_target = await client.post(
        "/api/v1/questions",
        headers=helene_h,
        json={
            "question_text": "Calibration antenne ORION-SIGMA-99 sur lien satellite HELIOS ?",
            "target_user_id": str(_uid("user:claire")),
            "visibility": "restricted",
            "allowed_group_ids": [grp_helios],
            "channel": "copy",
        },
    )
    assert bad_target.status_code == 403

    # 3. Création question restreinte HELIOS vers Marc (habilité) -> 201
    created = await client.post(
        "/api/v1/questions",
        headers=helene_h,
        json={
            "question_text": "Calibration antenne ORION-SIGMA-99 sur lien satellite HELIOS ?",
            "target_user_id": str(_uid("user:marc")),
            "visibility": "restricted",
            "allowed_group_ids": [grp_helios],
            "channel": "copy",
        },
    )
    assert created.status_code == 201
    qid = created.json()["id"]
    assert created.json()["visibility"] == "restricted"
    assert created.json()["allowed_group_codes"] == ["GRP_PROG_HELIOS"]

    # 4. Redirection vers un collègue non habilité -> 403
    assert (
        await client.post(
            f"/api/v1/questions/{qid}/reroute",
            headers=helene_h,
            json={"to_user_id": str(_uid("user:claire")), "reason": "Test refus ACL"},
        )
    ).status_code == 403

    # Redirection vers le Directeur (habilité HELIOS) + résolution pour activer B_rerouting
    assert (
        await client.post(
            f"/api/v1/questions/{qid}/reroute",
            headers=helene_h,
            json={"to_user_id": str(_uid("user:director")), "reason": "Arbitrage HELIOS"},
        )
    ).status_code == 200
    assert (
        await client.post(
            f"/api/v1/questions/{qid}/resolve",
            headers=helene_h,
            json={"status": "resolved", "resolution_notes": "Paramètre secret ORION-SIGMA-99 OK"},
        )
    ).status_code == 200

    # 5. Claire (non habilitée) -> 404 strict sur détail/vote/reroute/resolve/solicitation
    assert (await client.get(f"/api/v1/questions/{qid}", headers=claire_h)).status_code == 404
    assert (
        await client.post(
            f"/api/v1/questions/{qid}/vote", headers=claire_h, json={"is_useful": True}
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/questions/{qid}/reroute",
            headers=claire_h,
            json={"to_user_id": str(_uid("user:julien"))},
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/questions/{qid}/resolve",
            headers=claire_h,
            json={"status": "resolved"},
        )
    ).status_code == 404
    assert (
        await client.post(
            "/api/v1/solicitations",
            headers=claire_h,
            json={
                "question_id": qid,
                "target_user_id": str(_uid("user:director")),
                "question_text": "Test fuite question restreinte",
                "channel": "copy",
            },
        )
    ).status_code == 404

    # Absente de GET /questions et de /search/ask (zéro fuite texte ET B_rerouting == 0)
    claire_list = await client.get("/api/v1/questions", headers=claire_h)
    assert "ORION-SIGMA-99" not in claire_list.text

    ask_claire = await client.post(
        "/api/v1/search/ask",
        headers=claire_h,
        json={"query": "Calibration antenne ORION-SIGMA-99 sur lien satellite HELIOS"},
    )
    assert ask_claire.status_code == 200
    ask_claire_data = ask_claire.json()
    assert all(sq["id"] != qid for sq in ask_claire_data["similar_questions"])
    assert "ORION-SIGMA-99" not in json.dumps(ask_claire_data["similar_questions"])
    for exp in ask_claire_data["experts"]:
        assert "ORION-SIGMA-99" not in json.dumps(exp["evidence"])
        if exp["email"] in ("philippe.moreau@demo.local", "marc.delacroix@demo.local"):
            assert exp["breakdown"]["rerouting_bonus"] == 0.0

    # Requête proche sans le jeton secret : aucune fuite dans toute la réponse JSON sérialisée
    ask_claire_generic = await client.post(
        "/api/v1/search/ask",
        headers=claire_h,
        json={"query": "Calibration antenne sur lien satellite HELIOS"},
    )
    assert ask_claire_generic.status_code == 200
    assert "ORION-SIGMA-99" not in ask_claire_generic.text

    # 6. Marc (habilité HELIOS) voit la question en direct ET dans les questions similaires
    assert (await client.get(f"/api/v1/questions/{qid}", headers=marc_h)).status_code == 200
    ask_marc = await client.post(
        "/api/v1/search/ask",
        headers=marc_h,
        json={"query": "Calibration antenne ORION-SIGMA-99 sur lien satellite HELIOS"},
    )
    assert ask_marc.status_code == 200
    assert any(
        sq["id"] == qid and sq["allowed_group_codes"] == ["GRP_PROG_HELIOS"]
        for sq in ask_marc.json()["similar_questions"]
    )

    # 7. Kit de passation du Directeur : invisible pour Olivier (non HELIOS), visible pour Hélène
    hk_olivier = await client.get(
        f"/api/v1/manager/handover/{_uid('user:director')}", headers=olivier_h
    )
    assert hk_olivier.status_code == 200
    assert "ORION-SIGMA-99" not in hk_olivier.text

    hk_helene = await client.get(
        f"/api/v1/manager/handover/{_uid('user:director')}", headers=helene_h
    )
    assert hk_helene.status_code == 200
    assert "ORION-SIGMA-99" in hk_helene.text

    # 8. Question éphémère privée : visible auteur/référent, 404 tiers, JAMAIS en similar_questions
    ephem = await client.post(
        "/api/v1/questions",
        headers=claire_h,
        json={
            "question_text": "Demande confidentielle PRIVATE-EPHEMERAL-777 sur certificat interne",
            "target_user_id": str(_uid("user:julien")),
            "visibility": "public",
            "is_private_ephemeral": True,
            "channel": "copy",
        },
    )
    assert ephem.status_code == 201
    eid = ephem.json()["id"]
    assert ephem.json()["is_private_ephemeral"] is True
    assert (await client.get(f"/api/v1/questions/{eid}", headers=claire_h)).status_code == 200
    assert (await client.get(f"/api/v1/questions/{eid}", headers=julien_h)).status_code == 200
    assert (await client.get(f"/api/v1/questions/{eid}", headers=lucas_h)).status_code == 404
    assert (
        "PRIVATE-EPHEMERAL-777" not in (await client.get("/api/v1/questions", headers=lucas_h)).text
    )

    # Jamais indexée dans similar_questions même pour l'auteur
    ask_ephem = await client.post(
        "/api/v1/search/ask",
        headers=claire_h,
        json={"query": "Demande confidentielle PRIVATE-EPHEMERAL-777 sur certificat interne"},
    )
    assert ask_ephem.status_code == 200
    assert all(sq["id"] != eid for sq in ask_ephem.json()["similar_questions"])

    # Absente du kit de passation pour un manager tiers
    hk_julien = await client.get(
        f"/api/v1/manager/handover/{_uid('user:julien')}", headers=helene_h
    )
    assert hk_julien.status_code == 200
    assert "PRIVATE-EPHEMERAL-777" not in hk_julien.text


async def test_focus_max_date_utc_and_cooldown_lifecycle(
    seeded_client: tuple[httpx.AsyncClient, str],
) -> None:
    client, _ = seeded_client
    claire_h = {"X-Dev-User-Email": "claire.dubois@demo.local"}  # employee, max 7j, cooldown 7j

    # Config publique expose focus_cooldown_days
    pub_cfg = await client.get("/api/v1/config/public")
    assert pub_cfg.status_code == 200
    assert pub_cfg.json()["focus_cooldown_days"] == 7

    # 1. Activation Focus exactement à J + 7 fin de journée UTC (`23:59:00Z`) -> 200 OK (P0-7)
    max_day_str = (datetime.now(UTC) + timedelta(days=7)).strftime("%Y-%m-%d")
    act = await client.patch(
        "/api/v1/profile/availability",
        headers=claire_h,
        json={
            "availability_status": "focus",
            "focus_until": f"{max_day_str}T23:59:00Z",
            "weekly_quota_max": 5,
            "is_volunteer_reviewer": False,
        },
    )
    assert act.status_code == 200
    assert act.json()["availability_status"] == "focus"

    # 2. Modification du quota pendant un Focus actif -> 200 OK
    upd = await client.patch(
        "/api/v1/profile/availability",
        headers=claire_h,
        json={
            "availability_status": "focus",
            "focus_until": f"{max_day_str}T23:59:00Z",
            "weekly_quota_max": 4,
            "is_volunteer_reviewer": True,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["weekly_quota_max"] == 4

    # 3. Sortie du mode Focus -> enregistre last_focus_ended_at et expose focus_cooldown_until
    leave = await client.patch(
        "/api/v1/profile/availability",
        headers=claire_h,
        json={
            "availability_status": "open",
            "focus_until": None,
            "weekly_quota_max": 5,
            "is_volunteer_reviewer": False,
        },
    )
    assert leave.status_code == 200
    assert leave.json()["last_focus_ended_at"] is not None
    assert leave.json()["focus_cooldown_until"] is not None

    # 4. Réactivation immédiate bloquée par le délai de carence (400)
    re_act = await client.patch(
        "/api/v1/profile/availability",
        headers=claire_h,
        json={
            "availability_status": "focus",
            "focus_until": f"{(datetime.now(UTC) + timedelta(days=2)).strftime('%Y-%m-%d')}T23:59:00Z",
            "weekly_quota_max": 5,
            "is_volunteer_reviewer": False,
        },
    )
    assert re_act.status_code == 400
    assert "carence" in re_act.text.lower()
