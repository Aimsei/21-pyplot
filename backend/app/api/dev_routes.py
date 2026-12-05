"""
Routeur API — endpoint de seed pour les données de démo (dev uniquement).
La fonction `seed_demo_data()` est aussi appelée automatiquement au démarrage
quand SEED_DEMO_DATA=true (environnement de développement).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db import get_db_session
from app.db.models import (
    AvailabilityStatus,
    Department,
    IdeaStatus,
    JobProfile,
    Project,
    ProjectAuthor,
    Question,
    QuestionStatus,
    Skill,
    User,
    UserSkill,
    SkillValidationStatus,
)

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/dev", tags=["dev"])


async def seed_demo_data(db: AsyncSession) -> dict[str, object]:
    """Crée des données de démo si la base est vide. Idempotent."""
    # Idempotent : ne seed que si aucun utilisateur n'existe
    existing = await db.execute(select(User).limit(1))
    if existing.scalar_one_or_none() is not None:
        logger.info("seed_skipped", reason="users already exist")
        return {"seeded": False, "reason": "data already present"}

    now = datetime.now(timezone.utc)

    # Départements
    dept_it = Department(name="IT & Digital")
    dept_rh = Department(name="Ressources Humaines")
    dept_fin = Department(name="Finance")
    db.add_all([dept_it, dept_rh, dept_fin])
    await db.flush()

    # Fiches de poste
    jt_dev = JobProfile(title="Développeur Full-Stack", department_id=dept_it.id)
    jt_cyber = JobProfile(title="Expert Cybersécurité", department_id=dept_it.id)
    jt_rh = JobProfile(title="Chargé RH", department_id=dept_rh.id)
    db.add_all([jt_dev, jt_cyber, jt_rh])
    await db.flush()

    # Utilisateurs
    alice = User(
        email="alice.dupont@client.example.com", display_name="Alice Dupont",
        sso_subject="sso-alice", department_id=dept_it.id, job_profile_id=jt_dev.id,
        hierarchical_level=2, availability=AvailabilityStatus.AVAILABLE, weekly_quota=10,
    )
    bob = User(
        email="bob.martin@client.example.com", display_name="Bob Martin",
        sso_subject="sso-bob", department_id=dept_it.id, job_profile_id=jt_cyber.id,
        hierarchical_level=3, availability=AvailabilityStatus.URGENCY_ONLY, weekly_quota=5,
    )
    claire = User(
        email="claire.petit@client.example.com", display_name="Claire Petit",
        sso_subject="sso-claire", department_id=dept_rh.id, job_profile_id=jt_rh.id,
        hierarchical_level=2, availability=AvailabilityStatus.FOCUS,
        focus_until=now,
    )
    db.add_all([alice, bob, claire])
    await db.flush()

    # Compétences
    skill_py = Skill(name="Python", category="développement", synonyms=["py", "python3"])
    skill_sec = Skill(name="Cybersécurité", category="sécurité", synonyms=["sécurité info", "pentest"])
    skill_rgpd = Skill(name="RGPD", category="juridique", synonyms=["protection des données"])
    db.add_all([skill_py, skill_sec, skill_rgpd])
    await db.flush()

    db.add_all([
        UserSkill(user_id=alice.id, skill_id=skill_py.id, validation_status=SkillValidationStatus.VALIDATED),
        UserSkill(user_id=bob.id, skill_id=skill_sec.id, validation_status=SkillValidationStatus.VALIDATED),
        UserSkill(user_id=claire.id, skill_id=skill_rgpd.id, validation_status=SkillValidationStatus.PENDING),
    ])

    # Projets
    proj1 = Project(
        title="Migration cloud AWS", description="Migration de l'infrastructure on-premise vers AWS",
        status=IdeaStatus.EN_COURS,
    )
    proj2 = Project(
        title="Refonte portail RH", description="Nouveau portail self-service pour les collaborateurs",
        status=IdeaStatus.IDEE,
    )
    db.add_all([proj1, proj2])
    await db.flush()
    db.add_all([
        ProjectAuthor(project_id=proj1.id, user_id=alice.id, role="initiator"),
        ProjectAuthor(project_id=proj2.id, user_id=claire.id, role="initiator"),
    ])

    # Questions
    q1 = Question(
        author_id=alice.id,
        content="Comment configurer le VPN entreprise sur Mac ?",
        status=QuestionStatus.FROZEN,
        utility_score=5,
    )
    q2 = Question(
        author_id=claire.id,
        content="Quelle est la procédure de demande de congés RTT ?",
        status=QuestionStatus.TEMPORARY,
        expires_at=now,
        utility_score=3,
    )
    db.add_all([q1, q2])

    await db.commit()
    logger.info("seed_completed", users=3, projects=2, questions=2)
    return {
        "seeded": True,
        "departments": 3,
        "users": 3,
        "skills": 3,
        "projects": 2,
        "questions": 2,
        "user_ids": {
            "alice": str(alice.id),
            "bob": str(bob.id),
            "claire": str(claire.id),
        },
    }


@router.post("/seed")
async def seed_endpoint(db: AsyncSession = Depends(get_db_session)) -> dict[str, object]:
    """Endpoint manuel pour (re)créer les données de démo."""
    return await seed_demo_data(db)
