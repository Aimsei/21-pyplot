"""Script de seed idempotent — scénario réaliste AéroDéfense Industries.

Peuple la base avec :
- 5 groupes d'habilitation (`GRP_ALL`, `GRP_CYBER_CONF`, `GRP_PROG_HELIOS`, `GRP_PROG_AETHER`, `GRP_CERTIF_NDA`)
- 6 départements
- 8 fiches de poste vectorisées
- 24 compétences avec acronymes/synonymes internes
- 18 profils réalistes (salariée non habilitée, stagiaire, experte sur-sollicitée,
  focus, urgences uniquement, expert habilité HELIOS, managers, partant pour kit de passation,
  volontaires Esprit critique, admin)
- 13 initiatives couvrant `public`, `summary_only`, `restricted`, `archived` (avec motif),
  `pending_validation`, et une fusion (`merged_into`) avec paternité préservée
- 9 questions passées (résolues avec comptes-rendus libres + liens, temporaire active,
  temporaire expirée, votes d'utilité) et 2 chaînes de rerouting multi-sauts
- Sollicitations récentes (< 7j pour le lissage) et anciennes (> 35j pour tester la purge RGPD 30j)
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any, TypedDict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig
from app.modules.auth_acl.models import SecurityGroup, UserGroup
from app.modules.embeddings_client.services import (
    EmbeddingsPort,
    compute_initiative_embeddings,
)
from app.modules.identity_org.models import (
    Department,
    JobDescription,
    OrganizationConfigAudit,
    User,
)
from app.modules.initiatives.models import (
    Initiative,
    InitiativeLink,
    InitiativeMember,
    InitiativeSkill,
)
from app.modules.questions_rerouting.models import Question, QuestionReroute, QuestionVote
from app.modules.shield_fairness.models import Solicitation
from app.modules.skills_profile.models import Skill, UserSkill

logger = logging.getLogger(__name__)

_NS = uuid.UUID("a3e7f190-5b42-4c8d-9f11-210000000001")


def _uid(key: str) -> uuid.UUID:
    return uuid.uuid5(_NS, key)


class _InitiativeSpec(TypedDict):
    key: str
    title: str
    public_summary: str
    full_description: str | None
    visibility: str
    groups: list[str]
    status: str
    archive_reason: str | None
    dept: str
    creator: str
    validator: str | None
    days_ago: int
    members: list[tuple[str, str]]
    skills: list[str]


class _QuestionSpec(TypedDict):
    key: str
    author: str
    dept: str
    text: str
    init_ref: str
    final_ref: str
    status: str
    notes: str | None
    links: list[str]
    attachment: str | None
    is_temp: bool
    exp_days: int | None
    expired: bool
    usefulness: int
    days_ago: int
    reroutes: list[tuple[str, str, str, str]]


async def _upsert_by_id(
    session: AsyncSession, model_cls: type[Any], obj_id: uuid.UUID, **kwargs: Any
) -> Any:
    existing = await session.get(model_cls, obj_id)
    if existing is None:
        instance = model_cls(id=obj_id, **kwargs)
        session.add(instance)
        return instance
    for key, val in kwargs.items():
        if model_cls is Initiative and key in ("created_by", "created_at"):
            continue
        setattr(existing, key, val)
    return existing


async def seed_database(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    build_config: BuildConfig,
    runtime_config: RuntimeConfig,
) -> dict[str, int]:
    """Insère ou met à jour de manière idempotente tout le jeu de démonstration."""
    now = datetime.now(UTC)

    # 0. Snapshot de config runtime active
    cfg_hash = runtime_config.content_hash()
    existing_cfg = await session.scalar(
        select(OrganizationConfigAudit).where(OrganizationConfigAudit.config_hash == cfg_hash)
    )
    if existing_cfg is None:
        session.add(
            OrganizationConfigAudit(
                id=_uid(f"org_cfg:{cfg_hash}"),
                config_hash=cfg_hash,
                organization_name=runtime_config.organization.name,
                build_version=build_config.app.version,
                embedding_model=build_config.embedding.model_name,
                embedding_dimension=build_config.embedding.dimension,
                config_snapshot=runtime_config.model_dump(mode="json"),
            )
        )

    # 1. Groupes d'habilitation
    groups_data = [
        ("GRP_ALL", "Collaborateurs internes", "Groupe par défaut de tous les salariés."),
        (
            "GRP_CYBER_CONF",
            "Cybersécurité Confidentiel",
            "Accès audits crypto, HSM et PKI internes.",
        ),
        (
            "GRP_PROG_HELIOS",
            "Programme Défense HELIOS",
            "Habilitation restreinte programme HELIOS.",
        ),
        ("GRP_PROG_AETHER", "Programme R&D AETHER", "Accès spécifications détaillées AETHER."),
        (
            "GRP_CERTIF_NDA",
            "Certification & Export Control",
            "Accès dossiers ITAR / DO-178C sensibles.",
        ),
    ]
    group_ids: dict[str, uuid.UUID] = {}
    for code, name, desc in groups_data:
        gid = _uid(f"grp:{code}")
        group_ids[code] = gid
        await _upsert_by_id(session, SecurityGroup, gid, code=code, name=name, description=desc)

    # 2. Départements
    depts_data = [
        ("CYBER", "Cybersécurité & Cryptographie", "Toulouse — Bât. A"),
        ("EMBED", "Systèmes Embarqués & Avionique", "Toulouse — Bât. C"),
        ("DATA", "IA Frugale & Data Industrielle", "Lille — EuraTechnologies"),
        ("QUAL", "Qualité, Certification & Juridique", "Paris — Siège"),
        ("INFRA", "Infrastructure Souveraine & DevSecOps", "Lille — Datacenter"),
        ("DIR", "Direction Technique & Programmes", "Paris — Siège"),
    ]
    dept_ids: dict[str, uuid.UUID] = {}
    for code, name, site in depts_data:
        did = _uid(f"dept:{code}")
        dept_ids[code] = did
        await _upsert_by_id(session, Department, did, code=code, name=name, site_location=site)
    await session.flush()

    # 3. Fiches de poste
    jobs_data = [
        (
            "JD_CRYPTO",
            "CYBER",
            "Architecte Cryptographie & PKI",
            "Conçoit les architectures PKI, HSM, signature électronique RGS et transition post-quantique.",
            "Validation schémas cryptographiques, gestion des clés HSM, homologation ANSSI/RGS, support équipes embarquées.",
        ),
        (
            "JD_SECOPS",
            "CYBER",
            "Ingénieur Cybersécurité Produit & SCADA",
            "Sécurise les réseaux industriels OT/SCADA, réalise les analyses de risques EBIOS RM et audits SBOM.",
            "Analyse vulnérabilités CVE, durcissement Linux embarqué, ateliers EBIOS RM, conformité NIS2.",
        ),
        (
            "JD_AVIONICS",
            "EMBED",
            "Ingénieur Logiciel Embarqué DO-178C",
            "Développe et vérifie les logiciels temps réel critiques en C/C++ et Rust selon DO-178C.",
            "Conception bus ARINC 429 / CAN, traçabilité exigences, tests sur banc HIL, revues certification.",
        ),
        (
            "JD_DATA",
            "DATA",
            "Ingénieur Data & IA Frugale",
            "Met en œuvre des pipelines NLP/embeddings locaux, recherche vectorielle pgvector et maintenance prédictive.",
            "Déploiement ONNX air-gapped, optimisation CPU, qualité de données capteurs industriels, Python/SQL.",
        ),
        (
            "JD_QUAL",
            "QUAL",
            "Responsable Certification & Export Control",
            "Pilote la conformité réglementaire DO-178C, ISO 27001, RGPD/CSE et contrôle export ITAR/EAR.",
            "Instruction dossiers réglementaires, revues juridiques projets, audits fournisseurs, dialogue CSE.",
        ),
        (
            "JD_DEVSECOPS",
            "INFRA",
            "Ingénieur Plateforme Air-Gapped & Kubernetes",
            "Opère les plateformes On-Premise Docker/Kubernetes, PostgreSQL durci, GitLab CI et registres déconnectés.",
            "Automatisation chaînes air-gapped, MCO PostgreSQL, gestion certificats internes, sauvegardes.",
        ),
        (
            "JD_MANAGER",
            "CYBER",
            "Manager Ingénierie & Gouvernance",
            "Encadre l'équipe, valide les idées projets, gère les fiches de poste et orchestre les passations.",
            "Onboarding, arbitrage priorités, validation cadrage initiatives, suivi charge équipe sans flicage.",
        ),
        (
            "JD_DIRECTOR",
            "DIR",
            "Directeur Technique & Programmes",
            "Définit la feuille de route technologique souveraine et supervise les programmes stratégiques.",
            "Comités d'architecture, arbitrages budgétaires, relations autorités de qualification DGA/ANSSI.",
        ),
    ]
    job_texts = [f"{t}. {s} {r}" for _, _, t, s, r in jobs_data]
    job_vecs = await embeddings.embed_texts(job_texts, input_type="passage")
    job_ids: dict[str, uuid.UUID] = {}
    for (code, dcode, title, summary, resp), vec in zip(jobs_data, job_vecs, strict=True):
        jid = _uid(f"jd:{code}")
        job_ids[code] = jid
        await _upsert_by_id(
            session,
            JobDescription,
            jid,
            department_id=dept_ids[dcode],
            title=title,
            summary=summary,
            responsibilities=resp,
            embedding=vec,
        )
    await session.flush()

    # 4. Compétences (24 compétences + acronymes internes)
    skills_data = [
        (
            "pki",
            "Infrastructure à Clés Publiques (PKI)",
            "Cybersécurité",
            ["PKI", "X509", "mTLS", "CA", "OCSP"],
            "Gestion des certificats internes, autorités de certification et authentification mTLS.",
        ),
        (
            "pqc",
            "Cryptographie post-quantique",
            "Cybersécurité",
            ["PQC", "ML-KEM", "Kyber", "Dilithium", "crypto"],
            "Transition vers les algorithmes cryptographiques résistants au quantique et Python crypto.",
        ),
        (
            "hsm",
            "Modules de sécurité matériel (HSM)",
            "Cybersécurité",
            ["HSM", "PKCS11", "KMIP", "KMS"],
            "Intégration et cérémonie de clés sur HSM souverains qualifiés.",
        ),
        (
            "ebios",
            "Analyse de risques EBIOS RM",
            "Cybersécurité",
            ["EBIOS", "EBIOS-RM", "ANSSI", "homologation", "RGS"],
            "Méthode ANSSI d'analyse de risques et dossiers d'homologation RGS.",
        ),
        (
            "scada",
            "Sécurité OT / SCADA",
            "Cybersécurité",
            ["SCADA", "OT", "PLC", "Modbus", "OPC-UA"],
            "Cloisonnement et supervision des réseaux industriels et automates.",
        ),
        (
            "sbom",
            "Gestion SBOM & vulnérabilités",
            "Cybersécurité",
            ["SBOM", "CycloneDX", "SPDX", "CVE", "Trivy"],
            "Traçabilité des dépendances logicielles en environnement déconnecté.",
        ),
        (
            "do178c",
            "Certification DO-178C",
            "Embarqué",
            ["DO-178C", "DAL-A", "DAL-B", "ED-12C", "avionique"],
            "Développement et vérification de logiciels avioniques critiques.",
        ),
        (
            "arinc",
            "Bus avioniques ARINC 429 / CAN",
            "Embarqué",
            ["ARINC", "ARINC-429", "CAN", "AFDX", "MIL-STD-1553"],
            "Protocoles de communication temps réel déterministes embarqués.",
        ),
        (
            "rtos",
            "Systèmes temps réel (RTOS)",
            "Embarqué",
            ["RTOS", "VxWorks", "FreeRTOS", "Zephyr", "WCET"],
            "Ordonnancement déterministe et analyse de temps d'exécution pire cas.",
        ),
        (
            "rust-emb",
            "Rust embarqué & sûreté mémoire",
            "Embarqué",
            ["Rust", "no_std", "MISRA", "embedded"],
            "Développement critique en Rust no_std et interopérabilité C.",
        ),
        (
            "hil",
            "Bancs de test HIL",
            "Embarqué",
            ["HIL", "Hardware-in-the-Loop", "FPGA", "simulation"],
            "Validation automatisée de calculateurs sur bancs matériels.",
        ),
        (
            "pgvector",
            "PostgreSQL & pgvector",
            "Data & IA",
            ["pgvector", "HNSW", "pg_trgm", "PostgreSQL", "BM25"],
            "Recherche hybride vectorielle et lexicale dans PostgreSQL 16.",
        ),
        (
            "onnx",
            "Embeddings locaux & ONNX",
            "Data & IA",
            ["ONNX", "BGE-M3", "E5", "fastembed", "NLP", "embeddings"],
            "Inférence frugale sur CPU/GPU sans LLM génératif ni appel cloud.",
        ),
        (
            "python-async",
            "Python async & FastAPI",
            "Data & IA",
            ["Python", "FastAPI", "SQLAlchemy", "asyncpg", "Pydantic"],
            "APIs Python typées asynchrones et architecture modulaire.",
        ),
        (
            "pred-maint",
            "Maintenance prédictive capteurs",
            "Data & IA",
            ["vibration", "anomalie", "séries temporelles", "MCO", "télémétrie"],
            "Détection d'anomalies sur signaux industriels et moteurs.",
        ),
        (
            "signal",
            "Traitement du signal radar/RF",
            "Data & IA",
            ["RF", "FFT", "DSP", "radar", "filtrage"],
            "Filtrage numérique et analyse spectrale temps réel.",
        ),
        (
            "itar",
            "Export Control ITAR / EAR",
            "Juridique & Qualité",
            ["ITAR", "EAR", "biens double usage", "CIEEMG"],
            "Conformité réglementaire exportation défense et double usage.",
        ),
        (
            "rgpd-cse",
            "RGPD & dialogue social CSE",
            "Juridique & Qualité",
            ["RGPD", "CSE", "CNIL", "AIPD", "DPO", "anonymisation"],
            "Analyse d'impact AIPD, minimisation des données et conformité CSE.",
        ),
        (
            "iso27001",
            "ISO 27001 & audits qualité",
            "Juridique & Qualité",
            ["ISO-27001", "EN-9100", "audit", "SMSI"],
            "Pilotage du système de management de la sécurité de l'information.",
        ),
        (
            "airgap",
            "Déploiement Air-Gapped",
            "Infrastructure",
            ["air-gapped", "offline", "SecNumCloud", "On-Premise"],
            "Chaînes de livraison conteneurisées déconnectées d'Internet.",
        ),
        (
            "k8s",
            "Kubernetes & Docker durcis",
            "Infrastructure",
            ["Kubernetes", "K8s", "Helm", "Docker", "rootless"],
            "Orchestration souveraine et durcissement de conteneurs.",
        ),
        (
            "gitlab-ci",
            "GitLab CI / DevSecOps",
            "Infrastructure",
            ["GitLab", "CI/CD", "SAST", "artefacts", "Nexus"],
            "Pipelines reproductibles et signature d'artefacts internes.",
        ),
        (
            "mco",
            "Maintien en Condition Opérationnelle",
            "Infrastructure",
            ["MCO", "MCS", "PRA", "PCA", "SRE"],
            "Supervision, astreinte, plans de reprise d'activité et sauvegarde.",
        ),
        (
            "sso-oidc",
            "Identité SSO OIDC / LDAP",
            "Infrastructure",
            ["OIDC", "SAML", "Keycloak", "ADFS", "LDAP", "AD", "ACL"],
            "Fédération d'identité et synchronisation des groupes d'habilitation.",
        ),
    ]
    skill_texts = [
        f"{name} ({', '.join(syn)}) — {cat}. {desc}" for _, name, cat, syn, desc in skills_data
    ]
    skill_vecs = await embeddings.embed_texts(skill_texts, input_type="passage")
    skill_ids: dict[str, uuid.UUID] = {}
    for (slug, name, cat, syn, desc), vec in zip(skills_data, skill_vecs, strict=True):
        sid = _uid(f"skill:{slug}")
        skill_ids[slug] = sid
        await _upsert_by_id(
            session,
            Skill,
            sid,
            slug=slug,
            name=name,
            category=cat,
            synonyms=syn,
            description=desc,
            embedding=vec,
        )
    await session.flush()

    # 5. Utilisateurs (18 profils réalistes)
    # (key, email, full_name, role, hierarchy_level, dept, jd, manager_key, avail, focus_days, quota, volunteer, depart_days, groups)
    users_spec: list[
        tuple[
            str,
            str,
            str,
            str,
            int,
            str,
            str,
            str | None,
            str,
            int | None,
            int,
            bool,
            int | None,
            list[str],
        ]
    ] = [
        (
            "admin",
            "admin@demo.local",
            "Camille Laurent",
            "admin",
            6,
            "INFRA",
            "JD_DEVSECOPS",
            None,
            "open",
            None,
            10,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF"],
        ),
        (
            "director",
            "philippe.moreau@demo.local",
            "Philippe Moreau",
            "director",
            5,
            "DIR",
            "JD_DIRECTOR",
            None,
            "urgent_only",
            None,
            4,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF", "GRP_PROG_HELIOS", "GRP_PROG_AETHER", "GRP_CERTIF_NDA"],
        ),
        (
            "mgr_cyber",
            "helene.garnier@demo.local",
            "Hélène Garnier",
            "manager",
            4,
            "CYBER",
            "JD_MANAGER",
            "director",
            "open",
            None,
            6,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF", "GRP_PROG_HELIOS"],
        ),
        (
            "mgr_embed",
            "olivier.chevalier@demo.local",
            "Olivier Chevalier",
            "manager",
            4,
            "EMBED",
            "JD_MANAGER",
            "director",
            "open",
            None,
            6,
            False,
            None,
            ["GRP_ALL", "GRP_PROG_AETHER"],
        ),
        (
            "mgr_data",
            "valerie.renaud@demo.local",
            "Valérie Renaud",
            "manager",
            4,
            "DATA",
            "JD_MANAGER",
            "director",
            "open",
            None,
            6,
            False,
            None,
            ["GRP_ALL", "GRP_PROG_AETHER"],
        ),
        (
            "mgr_infra",
            "bruno.lefevre@demo.local",
            "Bruno Lefèvre",
            "manager",
            4,
            "INFRA",
            "JD_MANAGER",
            "director",
            "open",
            None,
            6,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF"],
        ),
        # Salariée standard NON habilitée (compte par défaut en mode dev)
        (
            "claire",
            "claire.dubois@demo.local",
            "Claire Dubois",
            "employee",
            2,
            "DATA",
            "JD_DATA",
            "mgr_data",
            "open",
            None,
            5,
            False,
            None,
            ["GRP_ALL"],
        ),
        # Stagiaire (niveau 1 : ne peut pas envoyer d'urgence au directeur niveau 5)
        (
            "lucas",
            "lucas.martin@demo.local",
            "Lucas Martin",
            "intern",
            1,
            "DATA",
            "JD_DATA",
            "mgr_data",
            "open",
            None,
            4,
            False,
            45,
            ["GRP_ALL"],
        ),
        # Experte sur-sollicitée (6 sollicitations sur 7j pour quota 5 => badge + lissage)
        (
            "nadia",
            "nadia.benali@demo.local",
            "Nadia Benali",
            "expert",
            3,
            "CYBER",
            "JD_CRYPTO",
            "mgr_cyber",
            "open",
            None,
            5,
            True,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF"],
        ),
        # Expert #2 PKI/HSM moins sollicité (doit remonter grâce au lissage sur Nadia)
        (
            "julien",
            "julien.mercier@demo.local",
            "Julien Mercier",
            "expert",
            3,
            "CYBER",
            "JD_CRYPTO",
            "mgr_cyber",
            "open",
            None,
            5,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF"],
        ),
        # Expert habilité HELIOS (compétence PQC visible, projet HELIOS invisible aux non-habilités)
        (
            "marc",
            "marc.delacroix@demo.local",
            "Marc Delacroix",
            "expert",
            3,
            "CYBER",
            "JD_CRYPTO",
            "mgr_cyber",
            "open",
            None,
            5,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF", "GRP_PROG_HELIOS"],
        ),
        # Expert en mode Focus (indisponible J+4)
        (
            "thomas",
            "thomas.leroy@demo.local",
            "Thomas Leroy",
            "expert",
            3,
            "EMBED",
            "JD_AVIONICS",
            "mgr_embed",
            "focus",
            4,
            5,
            False,
            None,
            ["GRP_ALL", "GRP_PROG_AETHER"],
        ),
        # Experte en mode Urgences uniquement
        (
            "sophie",
            "sophie.morel@demo.local",
            "Sophie Morel",
            "expert",
            3,
            "INFRA",
            "JD_DEVSECOPS",
            "mgr_infra",
            "urgent_only",
            None,
            5,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF"],
        ),
        # Collaborateur sur le départ (J+25) pour démonstration du Kit de passation
        (
            "antoine",
            "antoine.roux@demo.local",
            "Antoine Roux",
            "expert",
            3,
            "EMBED",
            "JD_AVIONICS",
            "mgr_embed",
            "open",
            None,
            5,
            True,
            25,
            ["GRP_ALL", "GRP_PROG_AETHER", "GRP_CERTIF_NDA"],
        ),
        # Volontaires Esprit critique + pairs complémentaires
        (
            "ines",
            "ines.fontaine@demo.local",
            "Inès Fontaine",
            "expert",
            3,
            "QUAL",
            "JD_QUAL",
            "director",
            "open",
            None,
            5,
            True,
            None,
            ["GRP_ALL", "GRP_CERTIF_NDA"],
        ),
        (
            "karim",
            "karim.hadj@demo.local",
            "Karim Hadj",
            "employee",
            2,
            "INFRA",
            "JD_DEVSECOPS",
            "mgr_infra",
            "open",
            None,
            6,
            False,
            None,
            ["GRP_ALL"],
        ),
        (
            "elise",
            "elise.girard@demo.local",
            "Élise Girard",
            "employee",
            2,
            "CYBER",
            "JD_SECOPS",
            "mgr_cyber",
            "open",
            None,
            5,
            False,
            None,
            ["GRP_ALL", "GRP_CYBER_CONF"],
        ),
        (
            "romain",
            "romain.blanchard@demo.local",
            "Romain Blanchard",
            "employee",
            2,
            "EMBED",
            "JD_AVIONICS",
            "mgr_embed",
            "open",
            None,
            5,
            False,
            None,
            ["GRP_ALL"],
        ),
    ]

    user_ids: dict[str, uuid.UUID] = {spec[0]: _uid(f"user:{spec[0]}") for spec in users_spec}
    # Première passe sans manager_id pour respecter l'auto-FK
    for (
        key,
        email,
        full_name,
        role,
        hlevel,
        dcode,
        jcode,
        _mgr,
        avail,
        fdays,
        quota,
        vol,
        dep_days,
        _grps,
    ) in users_spec:
        await _upsert_by_id(
            session,
            User,
            user_ids[key],
            sso_subject=f"demo-sub-{key}",
            email=email,
            full_name=full_name,
            role=role,
            hierarchy_level=hlevel,
            department_id=dept_ids[dcode],
            job_description_id=job_ids[jcode],
            availability_status=avail,
            focus_until=(now + timedelta(days=fdays)) if fdays is not None else None,
            last_focus_ended_at=None,
            weekly_quota_max=quota,
            is_volunteer_reviewer=vol,
            departure_date=(date.today() + timedelta(days=dep_days))
            if dep_days is not None
            else None,
            is_active=True,
        )
    await session.flush()

    for (
        key,
        _email,
        _full_name,
        _role,
        _hlevel,
        _dcode,
        _jcode,
        mgr_key,
        _avail,
        _fdays,
        _quota,
        _vol,
        _dep_days,
        grps,
    ) in users_spec:
        if mgr_key is not None:
            usr = await session.get(User, user_ids[key])
            if usr is not None:
                usr.manager_id = user_ids[mgr_key]
        for gcode in grps:
            exists_ug = await session.get(UserGroup, (user_ids[key], group_ids[gcode]))
            if exists_ug is None:
                session.add(UserGroup(user_id=user_ids[key], group_id=group_ids[gcode]))
    await session.flush()

    # 6. Compétences utilisateurs (inclut inférées en attente + 1 masquée pour démontrer le contrôle)
    # (user_key, skill_slug, level, source, validated, hidden, days_ago)
    user_skills_spec: list[tuple[str, str, int, str, bool, bool, int]] = [
        ("claire", "python-async", 4, "sirh", True, False, 10),
        ("claire", "pgvector", 4, "self_declared", True, False, 5),
        (
            "claire",
            "onnx",
            3,
            "connector_inferred",
            False,
            False,
            2,
        ),  # en attente validation 1-clic
        (
            "claire",
            "sbom",
            2,
            "connector_inferred",
            False,
            False,
            14,
        ),  # en attente validation 1-clic
        ("claire", "scada", 2, "sirh", True, True, 500),  # masquée volontairement par Claire
        ("lucas", "python-async", 3, "self_declared", True, False, 3),
        ("lucas", "onnx", 2, "self_declared", True, False, 7),
        # Nadia (sur-sollicitée) vs Julien (pair PKI/HSM moins sollicité)
        ("nadia", "pki", 5, "sirh", True, False, 4),
        ("nadia", "hsm", 5, "sirh", True, False, 12),
        ("nadia", "ebios", 4, "self_declared", True, False, 30),
        ("nadia", "sso-oidc", 4, "sirh", True, False, 20),
        ("julien", "pki", 5, "sirh", True, False, 6),
        ("julien", "hsm", 4, "sirh", True, False, 15),
        ("julien", "sso-oidc", 4, "self_declared", True, False, 10),
        # Marc (habilité HELIOS : compétence PQC visible, projet HELIOS classifié invisible)
        ("marc", "pqc", 5, "sirh", True, False, 2),
        ("marc", "hsm", 5, "sirh", True, False, 8),
        ("marc", "pki", 4, "sirh", True, False, 18),
        ("marc", "python-async", 4, "self_declared", True, False, 5),
        # Élise (OT/SCADA + SBOM)
        ("elise", "scada", 5, "sirh", True, False, 7),
        ("elise", "sbom", 4, "self_declared", True, False, 3),
        ("elise", "ebios", 4, "sirh", True, False, 40),
        # Embarqué : Thomas (Focus), Antoine (partant), Romain (successeur potentiel)
        ("thomas", "do178c", 5, "sirh", True, False, 5),
        ("thomas", "rust-emb", 5, "self_declared", True, False, 2),
        ("thomas", "rtos", 4, "sirh", True, False, 20),
        ("antoine", "do178c", 5, "sirh", True, False, 3),
        ("antoine", "arinc", 5, "sirh", True, False, 1),
        ("antoine", "hil", 5, "sirh", True, False, 4),
        ("antoine", "rtos", 4, "sirh", True, False, 12),
        ("romain", "arinc", 4, "sirh", True, False, 6),
        ("romain", "hil", 4, "self_declared", True, False, 9),
        ("romain", "do178c", 3, "sirh", True, False, 14),
        ("romain", "rtos", 3, "connector_inferred", True, False, 10),
        # Qualité / Juridique (Inès : volontaire Esprit critique)
        ("ines", "itar", 5, "sirh", True, False, 4),
        ("ines", "rgpd-cse", 5, "sirh", True, False, 2),
        ("ines", "iso27001", 4, "sirh", True, False, 15),
        ("ines", "do178c", 3, "sirh", True, False, 60),
        # Infra : Sophie (urgent_only), Karim (open)
        ("sophie", "airgap", 5, "sirh", True, False, 2),
        ("sophie", "k8s", 5, "sirh", True, False, 3),
        ("sophie", "mco", 5, "sirh", True, False, 7),
        ("sophie", "pgvector", 4, "self_declared", True, False, 11),
        ("karim", "airgap", 4, "sirh", True, False, 5),
        ("karim", "gitlab-ci", 5, "sirh", True, False, 1),
        ("karim", "k8s", 4, "sirh", True, False, 8),
        ("karim", "sbom", 4, "self_declared", True, False, 4),
        # Managers & Directeur
        ("mgr_cyber", "ebios", 5, "sirh", True, False, 20),
        ("mgr_cyber", "iso27001", 4, "sirh", True, False, 45),
        ("mgr_data", "onnx", 4, "sirh", True, False, 25),
        ("mgr_data", "pred-maint", 5, "sirh", True, False, 30),
        ("mgr_embed", "do178c", 4, "sirh", True, False, 90),
        ("mgr_infra", "mco", 4, "sirh", True, False, 30),
        ("director", "ebios", 4, "sirh", True, False, 120),
        ("director", "itar", 4, "sirh", True, False, 180),
        ("director", "signal", 5, "sirh", True, False, 300),
        ("admin", "sso-oidc", 5, "sirh", True, False, 2),
        ("admin", "airgap", 4, "sirh", True, False, 5),
    ]
    for ukey, sslug, lvl, src, val, hid, days_ago in user_skills_spec:
        usid = _uid(f"uskill:{ukey}:{sslug}")
        existing_us = await session.scalar(
            select(UserSkill).where(
                UserSkill.user_id == user_ids[ukey], UserSkill.skill_id == skill_ids[sslug]
            )
        )
        if existing_us is None:
            session.add(
                UserSkill(
                    id=usid,
                    user_id=user_ids[ukey],
                    skill_id=skill_ids[sslug],
                    proficiency_level=lvl,
                    source=src,
                    is_validated_by_user=val,
                    is_hidden_by_user=hid,
                    last_practiced_at=now - timedelta(days=days_ago),
                )
            )
    await session.flush()

    # 7. Initiatives (13 projets & idées : public, summary_only, restricted, archived, pending_validation, merged)
    initiatives_spec: list[_InitiativeSpec] = [
        {
            "key": "init_sbom",
            "title": "Plateforme automatisée de génération SBOM CycloneDX offline",
            "public_summary": "Génération et vérification automatique de nomenclatures logicielles SBOM CycloneDX dans GitLab CI en environnement air-gapped.",
            "full_description": "Intègre Syft/Trivy en miroir interne déconnecté pour produire un SBOM signé à chaque release Docker et alerter sur les CVE critiques sans accès Internet.",
            "visibility": "public",
            "groups": [],
            "status": "deployed",
            "archive_reason": None,
            "dept": "INFRA",
            "creator": "karim",
            "validator": "mgr_infra",
            "days_ago": 45,
            "members": [("karim", "initiator"), ("karim", "lead"), ("elise", "contributor")],
            "skills": ["sbom", "gitlab-ci", "airgap"],
        },
        {
            "key": "init_pki_mtls",
            "title": "Renouvellement automatisé des certificats PKI et mTLS inter-services",
            "public_summary": "Déploiement d'une autorité interne ACME/PKI couplée au HSM pour la rotation automatique des certificats X509 et mTLS.",
            "full_description": "Réduit les pannes liées aux certificats expirés sur Kubernetes et les bancs de test industriels grâce à cert-manager connecté à l'HSM qualifié.",
            "visibility": "public",
            "groups": [],
            "status": "in_progress",
            "archive_reason": None,
            "dept": "CYBER",
            "creator": "nadia",
            "validator": "mgr_cyber",
            "days_ago": 20,
            "members": [("nadia", "initiator"), ("julien", "lead"), ("sophie", "contributor")],
            "skills": ["pki", "hsm", "k8s"],
        },
        {
            "key": "init_hil_bench",
            "title": "Standardisation des bancs de test HIL bus ARINC 429",
            "public_summary": "Outillage commun de simulation matérielle HIL et d'injection de trames ARINC 429 pour les campagnes de certification DO-178C.",
            "full_description": "Fournit des scripts Python reproductibles et des rapports de traçabilité exigés pour les revues DAL-B.",
            "visibility": "public",
            "groups": [],
            "status": "deployed",
            "archive_reason": None,
            "dept": "EMBED",
            "creator": "antoine",
            "validator": "mgr_embed",
            "days_ago": 60,
            "members": [("antoine", "initiator"), ("antoine", "lead"), ("romain", "contributor")],
            "skills": ["hil", "arinc", "do178c"],
        },
        {
            "key": "init_pred_maint",
            "title": "Détection frugale d'anomalies vibratoires turbines (MCO)",
            "public_summary": "Pipeline local d'analyse spectrale et maintenance prédictive sur capteurs vibratoires sans GPU cloud.",
            "full_description": "Détecte l'usure précoce des roulements en edge CPU à partir des relevés de télémétrie atelier et remonte des alertes MCO.",
            "visibility": "public",
            "groups": [],
            "status": "in_progress",
            "archive_reason": None,
            "dept": "DATA",
            "creator": "claire",
            "validator": "mgr_data",
            "days_ago": 15,
            "members": [("claire", "initiator"), ("claire", "lead"), ("lucas", "contributor")],
            "skills": ["pred-maint", "python-async", "onnx"],
        },
        {
            "key": "init_scada_seg",
            "title": "Micro-segmentation des réseaux ateliers OT / SCADA",
            "public_summary": "Isolation logique des automates Modbus/OPC-UA et journaux centralisés pour la conformité NIS2.",
            "full_description": "Met en place des diodes réseau, des sondes passives et des règles pare-feu dédiées par îlot de production.",
            "visibility": "public",
            "groups": [],
            "status": "scoping",
            "archive_reason": None,
            "dept": "CYBER",
            "creator": "elise",
            "validator": "mgr_cyber",
            "days_ago": 12,
            "members": [("elise", "initiator"), ("sophie", "contributor"), ("ines", "reviewer")],
            "skills": ["scada", "ebios", "iso27001"],
        },
        {
            "key": "init_rust_pilot",
            "title": "Pilote Rust no_std pour drivers embarqués critiques",
            "public_summary": "Évaluation de l'outillage Rust qualifié en vue d'une intégration progressive sur composants DO-178C.",
            "full_description": "Compare Ferrocene/Rust face au C MISRA sur un pilote CAN déterministe, avec mesure WCET et retour d'expérience certification.",
            "visibility": "public",
            "groups": [],
            "status": "idea",
            "archive_reason": None,
            "dept": "EMBED",
            "creator": "thomas",
            "validator": "mgr_embed",
            "days_ago": 8,
            "members": [("thomas", "initiator"), ("antoine", "co_initiator")],
            "skills": ["rust-emb", "do178c", "rtos"],
        },
        # Idée fusionnée (source archivée) -> init_sbom (démonstration paternité co_initiator)
        {
            "key": "init_sbom_dup_merged",
            "title": "Script d'inventaire CVE et dépendances Python offline",
            "public_summary": "Outil léger d'inventaire des paquets Python et alertes CVE pour les projets hors-ligne.",
            "full_description": "Idée fusionnée dans la plateforme CycloneDX SBOM afin d'éviter un doublon Shadow IT.",
            "visibility": "public",
            "groups": [],
            "status": "archived",
            "archive_reason": "Fusionnée dans la plateforme SBOM CycloneDX offline (paternité co-initiateur conservée).",
            "dept": "DATA",
            "creator": "claire",
            "validator": "mgr_data",
            "days_ago": 50,
            "members": [("claire", "initiator")],
            "skills": ["sbom", "python-async"],
        },
        # Projet archivé avec motif (fausse bonne idée à repérer en détection doublon)
        {
            "key": "init_archived_wiki",
            "title": "Chatbot LLM cloud sur la documentation SharePoint interne",
            "public_summary": "Prototype de moteur RAG connecté à une API LLM générative externe pour interroger les wikis internes.",
            "full_description": "Abandonné après évaluation RSSI/juridique pour incompatibilité souveraineté, ITAR et hallucinations sur les normes DO-178C.",
            "visibility": "public",
            "groups": [],
            "status": "archived",
            "archive_reason": "Rejeté par la RSSI et la direction juridique : fuite de données hors SecNumCloud et non-conformité ITAR/air-gapped.",
            "dept": "DATA",
            "creator": "mgr_data",
            "validator": "director",
            "days_ago": 180,
            "members": [("mgr_data", "initiator"), ("ines", "reviewer")],
            "skills": ["itar", "rgpd-cse"],
        },
        # Deux idées en attente de validation manager (file manager_workspace)
        {
            "key": "init_pending_1",
            "title": "Portail de suivi des expirations certificats bancs HIL",
            "public_summary": "Alerte automatique 30 jours avant expiration des certificats mTLS sur les bancs de test embarqués.",
            "full_description": "Propose d'interroger l'inventaire PKI interne pour notifier les responsables d'atelier avant coupure des tests.",
            "visibility": "public",
            "groups": [],
            "status": "pending_validation",
            "archive_reason": None,
            "dept": "CYBER",
            "creator": "elise",
            "validator": None,
            "days_ago": 2,
            "members": [("elise", "initiator")],
            "skills": ["pki", "hil"],
        },
        {
            "key": "init_pending_2",
            "title": "Kit d'audit automatisé RGPD des exports CSV internes",
            "public_summary": "Utilitaire CLI vérifiant l'absence de colonnes nominatives avant archivage longue durée des jeux de données.",
            "full_description": "Détecte par expressions régulières locales les emails, matricules et noms dans les exports statistiques CSE.",
            "visibility": "public",
            "groups": [],
            "status": "pending_validation",
            "archive_reason": None,
            "dept": "DATA",
            "creator": "lucas",
            "validator": None,
            "days_ago": 1,
            "members": [("lucas", "initiator")],
            "skills": ["rgpd-cse", "python-async"],
        },
        # Initiative SUMMARY_ONLY (résumé neutre public + mot-clé confidentiel ZIRCON-9 dans full_description)
        {
            "key": "init_aether",
            "title": "Programme AETHER — Calculateur modulaire nouvelle génération",
            "public_summary": "Étude d'architecture matérielle et logicielle pour calculateur avionique basse consommation.",
            "full_description": "CONFIDENTIEL AETHER : intègre le coprocesseur ZIRCON-9 cadencé à 1.4 GHz avec bus optique redondant KESTREL-42 et budget thermique 18W sous contrat client confidentiel.",
            "visibility": "summary_only",
            "groups": ["GRP_PROG_AETHER"],
            "status": "in_progress",
            "archive_reason": None,
            "dept": "EMBED",
            "creator": "thomas",
            "validator": "mgr_embed",
            "days_ago": 18,
            "members": [("thomas", "initiator"), ("antoine", "lead"), ("mgr_embed", "contributor")],
            "skills": ["do178c", "rtos", "arinc"],
        },
        # Initiative RESTRICTED #1 (Programme HELIOS — totalement invisible sans GRP_PROG_HELIOS)
        {
            "key": "init_helios",
            "title": "Programme HELIOS — Chiffrement satellite ORION-X7",
            "public_summary": "Système de chiffrement souverain classifié pour liaisons satellitaires tactiques ORION-X7.",
            "full_description": "CLASSIFIÉ HELIOS : implémentation hybride ML-KEM-1024 et AES-256-GCM sur carte HSM durcie radiations VALKYRIE-88 pour le compte DGA.",
            "visibility": "restricted",
            "groups": ["GRP_PROG_HELIOS"],
            "status": "in_progress",
            "archive_reason": None,
            "dept": "CYBER",
            "creator": "marc",
            "validator": "mgr_cyber",
            "days_ago": 7,
            "members": [
                ("marc", "initiator"),
                ("marc", "lead"),
                ("mgr_cyber", "contributor"),
                ("director", "reviewer"),
            ],
            "skills": ["pqc", "hsm"],
        },
        # Initiative RESTRICTED #2 (Dossier Export Control sensible)
        {
            "key": "init_export_nda",
            "title": "Audit ITAR — Sous-ensemble capteur COBALT-55",
            "public_summary": "Instruction confidentielle de classification export control pour composant COBALT-55.",
            "full_description": "RESTREINT NDA : analyse de ré-exportation des composants RF COBALT-55 et négociation licence CIEEMG.",
            "visibility": "restricted",
            "groups": ["GRP_CERTIF_NDA"],
            "status": "scoping",
            "archive_reason": None,
            "dept": "QUAL",
            "creator": "ines",
            "validator": "director",
            "days_ago": 10,
            "members": [("ines", "initiator"), ("antoine", "contributor")],
            "skills": ["itar", "signal"],
        },
    ]

    init_ids: dict[str, uuid.UUID] = {}
    for spec in initiatives_spec:
        key = spec["key"]
        iid = _uid(f"init:{key}")
        init_ids[key] = iid
        vis = spec["visibility"]
        title = spec["title"]
        pub_sum = spec["public_summary"]
        full_desc = spec["full_description"]
        pair = await compute_initiative_embeddings(
            embeddings,
            visibility=vis,
            title=title,
            public_summary=pub_sum,
            full_description=full_desc,
        )
        allowed_gids = [group_ids[g] for g in spec["groups"]]
        days_ago = spec["days_ago"]
        val_key = spec["validator"]
        created_ts = now - timedelta(days=days_ago)

        await _upsert_by_id(
            session,
            Initiative,
            iid,
            title=title,
            public_summary=pub_sum,
            full_description=full_desc,
            public_embedding=pair.public_embedding,
            private_embedding=pair.private_embedding,
            visibility=vis,
            allowed_group_ids=allowed_gids,
            status=spec["status"],
            archive_reason=spec["archive_reason"],
            department_id=dept_ids[spec["dept"]],
            created_by=user_ids[spec["creator"]],
            validated_by=user_ids[val_key] if val_key else None,
            validated_at=(created_ts + timedelta(days=1)) if val_key else None,
            created_at=created_ts,
            updated_at=now - timedelta(days=max(1, days_ago // 2)),
        )
        await session.flush()

        for mkey, mrole in spec["members"]:
            exists_m = await session.scalar(
                select(InitiativeMember).where(
                    InitiativeMember.initiative_id == iid,
                    InitiativeMember.user_id == user_ids[mkey],
                    InitiativeMember.role == mrole,
                )
            )
            if exists_m is None:
                session.add(
                    InitiativeMember(
                        id=_uid(f"imem:{key}:{mkey}:{mrole}"),
                        initiative_id=iid,
                        user_id=user_ids[mkey],
                        role=mrole,
                        joined_at=created_ts,
                    )
                )
        for sslug in spec["skills"]:
            exists_s = await session.get(InitiativeSkill, (iid, skill_ids[sslug]))
            if exists_s is None:
                session.add(InitiativeSkill(initiative_id=iid, skill_id=skill_ids[sslug]))

    # Conserver Claire comme co_initiator sur init_sbom suite à la fusion
    co_init_exists = await session.scalar(
        select(InitiativeMember).where(
            InitiativeMember.initiative_id == init_ids["init_sbom"],
            InitiativeMember.user_id == user_ids["claire"],
            InitiativeMember.role == "co_initiator",
        )
    )
    if co_init_exists is None:
        session.add(
            InitiativeMember(
                id=_uid("imem:init_sbom:claire:co_initiator"),
                initiative_id=init_ids["init_sbom"],
                user_id=user_ids["claire"],
                role="co_initiator",
                joined_at=now - timedelta(days=44),
            )
        )

    merge_link_id = _uid("ilink:sbom_merge")
    await _upsert_by_id(
        session,
        InitiativeLink,
        merge_link_id,
        source_initiative_id=init_ids["init_sbom_dup_merged"],
        target_initiative_id=init_ids["init_sbom"],
        link_type="merged_into",
        similarity_score=0.89,
        created_by=user_ids["mgr_infra"],
        notes="Fusion validée conjointement Data/Infra ; paternité initiale de Claire conservée en co-initiatrice.",
    )
    await session.flush()

    # 8. Questions passées (9 questions + 2 chaînes de rerouting)
    questions_spec: list[_QuestionSpec] = [
        {
            "key": "q_pki_cert",
            "author": "claire",
            "dept": "DATA",
            "text": "Comment renouveler un certificat client mTLS interne signé par la PKI sur un service Kubernetes ?",
            "init_ref": "karim",
            "final_ref": "julien",
            "status": "resolved",
            "notes": "Utiliser le ClusterIssuer interne `corp-hsm-ca` dans le namespace cible. Ne pas générer de clé privée manuellement ; la rotation est automatique à J-15.",
            "links": ["https://gitlab.internal.demo/infra/pki-docs/-/merge_requests/42"],
            "attachment": "procedure-mtls-k8s-v2.pdf",
            "is_temp": False,
            "exp_days": None,
            "expired": False,
            "usefulness": 6,
            "days_ago": 14,
            "reroutes": [
                ("karim", "nadia", "karim", "C'est géré côté PKI Cybersécurité"),
                ("nadia", "julien", "nadia", "Julien pilote le connecteur cert-manager/HSM"),
            ],
        },
        {
            "key": "q_sbom_airgap",
            "author": "lucas",
            "dept": "DATA",
            "text": "Comment générer un SBOM CycloneDX dans GitLab CI sans accès Internet pour une image Docker Python ?",
            "init_ref": "karim",
            "final_ref": "karim",
            "status": "resolved",
            "notes": "Inclure le template CI `templates/sbom-offline.yml` ; la base vulnérabilités Trivy est synchronisée chaque nuit sur le registre interne.",
            "links": [
                "https://gitlab.internal.demo/devsecops/ci-templates/-/blob/main/sbom-offline.yml"
            ],
            "attachment": None,
            "is_temp": False,
            "exp_days": None,
            "expired": False,
            "usefulness": 4,
            "days_ago": 9,
            "reroutes": [],
        },
        {
            "key": "q_arinc_hil",
            "author": "romain",
            "dept": "EMBED",
            "text": "Quelle configuration de débit utiliser sur le banc HIL pour injecter des trames ARINC 429 en mode haute vitesse ?",
            "init_ref": "thomas",
            "final_ref": "antoine",
            "status": "resolved",
            "notes": "Passer le commutateur carte #2 à 100 kbps avec parité impaire et charger le profil XML `dal-b-default`.",
            "links": ["https://gitlab.internal.demo/avionics/hil-scripts/-/issues/18"],
            "attachment": "capture-oscillo-arinc429.png",
            "is_temp": False,
            "exp_days": None,
            "expired": False,
            "usefulness": 5,
            "days_ago": 21,
            "reroutes": [
                (
                    "thomas",
                    "antoine",
                    "thomas",
                    "Antoine est le référent matériel des bancs HIL ARINC",
                )
            ],
        },
        {
            "key": "q_do178c_trace",
            "author": "claire",
            "dept": "DATA",
            "text": "Quelles preuves de traçabilité fournir pour un outil de test Python utilisé dans un contexte DO-178C DAL-B ?",
            "init_ref": "antoine",
            "final_ref": "antoine",
            "status": "resolved",
            "notes": "Vérifier le niveau TQL-5 (DO-330) : fiche de qualification outil + jeu de tests de non-régression archivé.",
            "links": [],
            "attachment": "checklist-tql5-do330.xlsx",
            "is_temp": False,
            "exp_days": None,
            "expired": False,
            "usefulness": 3,
            "days_ago": 32,
            "reroutes": [],
        },
        {
            "key": "q_itar_lib",
            "author": "elise",
            "dept": "CYBER",
            "text": "Pouvons-nous embarquer une bibliothèque open-source cryptographique américaine sans déclencher de contrainte ITAR ?",
            "init_ref": "ines",
            "final_ref": "ines",
            "status": "resolved",
            "notes": "En règle générale le code open-source public relève d'EAR (exception TSU) et non d'ITAR, sauf adaptation militaire spécifique. Faire valider la fiche produit avant release.",
            "links": [],
            "attachment": None,
            "is_temp": True,
            "exp_days": 60,
            "expired": False,
            "usefulness": 7,
            "days_ago": 11,
            "reroutes": [],
        },
        {
            "key": "q_temp_expired",
            "author": "karim",
            "dept": "INFRA",
            "text": "Qui gère le créneau de maintenance du registre Docker interne et la coupure proxy du bâtiment C ?",
            "init_ref": "sophie",
            "final_ref": "sophie",
            "status": "resolved",
            "notes": "Maintenance ponctuelle réalisée sur la fenêtre de migration d'octobre.",
            "links": [],
            "attachment": None,
            "is_temp": True,
            "exp_days": -10,
            "expired": True,
            "usefulness": 1,
            "days_ago": 42,
            "reroutes": [],
        },
        {
            "key": "q_rgpd_logs",
            "author": "claire",
            "dept": "DATA",
            "text": "Quelle est la durée maximale de conservation des logs applicatifs nominatifs validée avec le CSE ?",
            "init_ref": "ines",
            "final_ref": "ines",
            "status": "resolved",
            "notes": "30 jours glissants pour les historiques d'usage/sollicitations, puis anonymisation obligatoire des identifiants utilisateurs.",
            "links": [],
            "attachment": "avis-cse-2026-logs.pdf",
            "is_temp": False,
            "exp_days": None,
            "expired": False,
            "usefulness": 8,
            "days_ago": 19,
            "reroutes": [],
        },
        {
            "key": "q_pqc_python",
            "author": "claire",
            "dept": "DATA",
            "text": "Quelle librairie Python utiliser pour prototyper un échange de clés post-quantique ML-KEM en local ?",
            "init_ref": "marc",
            "final_ref": "marc",
            "status": "resolved",
            "notes": "Privilégier liboqs-python compilée en miroir interne ; éviter les bindings non audités.",
            "links": [],
            "attachment": None,
            "is_temp": True,
            "exp_days": 20,
            "expired": False,
            "usefulness": 4,
            "days_ago": 6,
            "reroutes": [],
        },
        {
            "key": "q_open_claire",
            "author": "claire",
            "dept": "DATA",
            "text": "Comment optimiser un index HNSW pgvector sur PostgreSQL 16 pour 500 000 documents en RAM limitée ?",
            "init_ref": "sophie",
            "final_ref": "sophie",
            "status": "open",
            "notes": None,
            "links": [],
            "attachment": None,
            "is_temp": False,
            "exp_days": None,
            "expired": False,
            "usefulness": 0,
            "days_ago": 2,
            "reroutes": [],
        },
    ]

    q_texts = [q["text"] for q in questions_spec]
    q_vecs = await embeddings.embed_texts(q_texts, input_type="passage")
    q_ids: dict[str, uuid.UUID] = {}
    for qspec, qvec in zip(questions_spec, q_vecs, strict=True):
        qkey = qspec["key"]
        qid = _uid(f"q:{qkey}")
        q_ids[qkey] = qid
        days_ago = qspec["days_ago"]
        exp_days = qspec["exp_days"]
        await _upsert_by_id(
            session,
            Question,
            qid,
            author_id=user_ids[qspec["author"]],
            department_id=dept_ids[qspec["dept"]],
            question_text=qspec["text"],
            embedding=qvec,
            initial_referent_id=user_ids[qspec["init_ref"]],
            final_referent_id=user_ids[qspec["final_ref"]],
            status=qspec["status"],
            resolution_notes=qspec["notes"],
            resolution_links=list(qspec["links"]),
            resolution_attachment_ref=qspec["attachment"],
            is_temporary=qspec["is_temp"],
            expires_at=(now + timedelta(days=exp_days)) if exp_days is not None else None,
            is_expired=qspec["expired"],
            usefulness_score=qspec["usefulness"],
            created_at=now - timedelta(days=days_ago),
            updated_at=now - timedelta(days=max(0, days_ago - 1)),
        )
        await session.flush()

        for step_idx, (fkey, tkey, bykey, reason) in enumerate(qspec["reroutes"], start=1):
            rid = _uid(f"reroute:{qkey}:{step_idx}")
            await _upsert_by_id(
                session,
                QuestionReroute,
                rid,
                question_id=qid,
                from_user_id=user_ids[fkey],
                to_user_id=user_ids[tkey],
                redirected_by_id=user_ids[bykey],
                step_order=step_idx,
                reason=reason,
                created_at=now - timedelta(days=days_ago) + timedelta(hours=step_idx * 2),
            )

    # Quelques votes idempotents cohérents
    sample_votes = [
        ("q_pki_cert", "lucas", True),
        ("q_rgpd_logs", "claire", True),
        ("q_itar_lib", "antoine", True),
    ]
    for qkey, ukey, is_useful in sample_votes:
        if await session.get(QuestionVote, (q_ids[qkey], user_ids[ukey])) is None:
            session.add(
                QuestionVote(
                    question_id=q_ids[qkey],
                    user_id=user_ids[ukey],
                    is_useful=is_useful,
                )
            )

    # 9. Sollicitations :
    # - 6 sollicitations récentes (< 7j) vers Nadia (quota 5 -> badge "Très sollicité" + lissage!)
    # - 2 sollicitations récentes pour les autres démos (y compris question ouverte de Claire)
    # - 4 sollicitations anciennes (> 35j, non purgées -> prêtes à tester la purge RGPD 30j)
    solicitations_spec: list[
        tuple[str, str | None, str, str, str, str, str, str, str, int, bool | None]
    ] = [
        # (key, qkey, req, target, req_dept, tgt_dept, skill, urgency, channel, days_ago, useful)
        (
            "s_nadia_1",
            "q_pki_cert",
            "claire",
            "nadia",
            "DATA",
            "CYBER",
            "pki",
            "normal",
            "teams",
            1,
            True,
        ),
        ("s_nadia_2", None, "lucas", "nadia", "DATA", "CYBER", "pki", "normal", "teams", 2, None),
        (
            "s_nadia_3",
            None,
            "karim",
            "nadia",
            "INFRA",
            "CYBER",
            "hsm",
            "high",
            "mattermost",
            2,
            True,
        ),
        (
            "s_nadia_4",
            None,
            "romain",
            "nadia",
            "EMBED",
            "CYBER",
            "pki",
            "normal",
            "mailto",
            3,
            None,
        ),
        (
            "s_nadia_5",
            None,
            "elise",
            "nadia",
            "CYBER",
            "CYBER",
            "ebios",
            "normal",
            "teams",
            4,
            True,
        ),
        (
            "s_nadia_6",
            None,
            "antoine",
            "nadia",
            "EMBED",
            "CYBER",
            "hsm",
            "normal",
            "tchap",
            5,
            True,
        ),
        # Julien : seulement 1 sollicitation cette semaine
        (
            "s_julien_1",
            "q_pki_cert",
            "claire",
            "julien",
            "DATA",
            "CYBER",
            "pki",
            "normal",
            "teams",
            3,
            True,
        ),
        # Question ouverte de Claire vers Sophie (pour tester feedback / rerouting directement dans l'UI!)
        (
            "s_claire_open",
            "q_open_claire",
            "claire",
            "sophie",
            "DATA",
            "INFRA",
            "pgvector",
            "normal",
            "teams",
            2,
            None,
        ),
        # Antoine (partant) sollicitations récentes
        (
            "s_antoine_1",
            "q_arinc_hil",
            "romain",
            "antoine",
            "EMBED",
            "EMBED",
            "arinc",
            "normal",
            "copy",
            4,
            True,
        ),
        # Anciennes sollicitations > 30 jours (éligibles à la purge RGPD nominative !)
        (
            "s_old_1",
            "q_do178c_trace",
            "claire",
            "antoine",
            "DATA",
            "EMBED",
            "do178c",
            "normal",
            "mailto",
            36,
            True,
        ),
        (
            "s_old_2",
            "q_temp_expired",
            "karim",
            "sophie",
            "INFRA",
            "INFRA",
            "k8s",
            "high",
            "teams",
            42,
            True,
        ),
        ("s_old_3", None, "elise", "ines", "CYBER", "QUAL", "itar", "normal", "mailto", 55, True),
        (
            "s_old_4",
            None,
            "romain",
            "thomas",
            "EMBED",
            "EMBED",
            "rtos",
            "normal",
            "slack",
            63,
            False,
        ),
    ]
    for (
        skey,
        sol_qkey,
        req,
        tgt,
        rdept,
        tdept,
        sslug,
        urg,
        chan,
        days_ago,
        useful,
    ) in solicitations_spec:
        sid = _uid(f"sol:{skey}")
        existing_sol = await session.get(Solicitation, sid)
        if existing_sol is None:
            status_val = "sent" if sol_qkey == "q_open_claire" else "resolved"
            session.add(
                Solicitation(
                    id=sid,
                    question_id=q_ids[sol_qkey] if sol_qkey else None,
                    requester_id=user_ids[req],
                    target_user_id=user_ids[tgt],
                    requester_department_id=dept_ids[rdept],
                    target_department_id=dept_ids[tdept],
                    primary_skill_id=skill_ids[sslug],
                    urgency_level=urg,
                    channel=chan,
                    status=status_val,
                    was_useful=useful,
                    created_at=now - timedelta(days=days_ago),
                )
            )

    await session.commit()
    result_summary: dict[str, int] = {
        "security_groups": len(groups_data),
        "departments": len(depts_data),
        "job_descriptions": len(jobs_data),
        "skills": len(skills_data),
        "users": len(users_spec),
        "initiatives": len(initiatives_spec),
        "questions": len(questions_spec),
        "solicitations": len(solicitations_spec),
    }
    logger.info("Seed terminé avec succès", extra={"structured": result_summary})
    return result_summary
