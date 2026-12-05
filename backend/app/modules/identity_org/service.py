"""
Service identity_org — gestion des utilisateurs, départements, fiches de poste,
onboarding équipe et kit de passation.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.core.logging import get_logger
from app.db.models import (
    Department,
    JobProfile,
    Project,
    ProjectAuthor,
    Question,
    User,
    UserSkill,
)
from app.modules.identity_org.schemas import (
    DepartmentDTO,
    HandoverReport,
    HandoverSuggestion,
    JobProfileCreate,
    JobProfileDTO,
    UserDTO,
)

logger = get_logger(__name__)


# --- Départements ---

async def list_departments(db: AsyncSession) -> list[DepartmentDTO]:
    result = await db.execute(select(Department).order_by(Department.name))
    return [DepartmentDTO(id=d.id, name=d.name, parent_id=d.parent_id) for d in result.scalars()]


async def get_department(db: AsyncSession, dept_id: uuid.UUID) -> DepartmentDTO:
    result = await db.execute(select(Department).where(Department.id == dept_id))
    dept = result.scalar_one_or_none()
    if dept is None:
        raise NotFoundError(f"Département {dept_id} introuvable")
    return DepartmentDTO(id=dept.id, name=dept.name, parent_id=dept.parent_id)


# --- Fiches de poste ---

async def create_job_profile(
    db: AsyncSession, data: JobProfileCreate, manager_id: uuid.UUID
) -> JobProfileDTO:
    profile = JobProfile(
        title=data.title,
        description=data.description,
        department_id=data.department_id,
        manager_id=manager_id,
    )
    db.add(profile)
    await db.flush()
    logger.info("job_profile_created", profile_id=str(profile.id), title=profile.title)
    return JobProfileDTO(
        id=profile.id,
        title=profile.title,
        description=profile.description,
        department_id=profile.department_id,
        manager_id=profile.manager_id,
    )


async def list_job_profiles(db: AsyncSession, manager_id: uuid.UUID | None = None) -> list[JobProfileDTO]:
    stmt = select(JobProfile)
    if manager_id is not None:
        stmt = stmt.where(JobProfile.manager_id == manager_id)
    result = await db.execute(stmt.order_by(JobProfile.title))
    return [
        JobProfileDTO(
            id=p.id, title=p.title, description=p.description,
            department_id=p.department_id, manager_id=p.manager_id,
        )
        for p in result.scalars()
    ]


async def assign_user_to_profile(
    db: AsyncSession, user_id: uuid.UUID, profile_id: uuid.UUID
) -> UserDTO:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise NotFoundError(f"Utilisateur {user_id} introuvable")
    result = await db.execute(select(JobProfile).where(JobProfile.id == profile_id))
    if result.scalar_one_or_none() is None:
        raise NotFoundError(f"Fiche de poste {profile_id} introuvable")
    user.job_profile_id = profile_id
    await db.flush()
    return UserDTO(
        id=user.id, email=user.email, display_name=user.display_name,
        department_id=user.department_id, job_profile_id=user.job_profile_id,
        manager_id=user.manager_id, hierarchical_level=user.hierarchical_level,
        is_active=user.is_active,
    )


# --- Onboarding équipe ---

async def onboard_team_member(
    db: AsyncSession,
    manager_id: uuid.UUID,
    email: str,
    display_name: str,
    department_id: uuid.UUID | None = None,
) -> UserDTO:
    """Rattache un nouveau collaborateur à l'équipe d'un manager."""
    user = User(
        email=email,
        display_name=display_name,
        sso_subject=f"pending-{email}",
        manager_id=manager_id,
        department_id=department_id,
    )
    db.add(user)
    await db.flush()
    logger.info("team_member_onboarded", user_id=str(user.id), manager_id=str(manager_id))
    return UserDTO(
        id=user.id, email=user.email, display_name=user.display_name,
        department_id=user.department_id, job_profile_id=user.job_profile_id,
        manager_id=user.manager_id, hierarchical_level=user.hierarchical_level,
        is_active=user.is_active,
    )


# --- Kit de passation ---

async def build_handover_report(
    db: AsyncSession, departing_user_id: uuid.UUID
) -> HandoverReport:
    """Agrège les projets et questions récurrents d'un partant et suggère des successeurs."""
    # Projets où la personne est référente (auteur)
    projects_result = await db.execute(
        select(Project.title)
        .join(ProjectAuthor, ProjectAuthor.project_id == Project.id)
        .where(ProjectAuthor.user_id == departing_user_id)
    )
    projects = [p for p in projects_result.scalars().all()]

    # Questions récurrentes adressées à cette personne (via rerouting)
    from app.db.models import ReroutingHop
    questions_result = await db.execute(
        select(Question.content)
        .join(ReroutingHop, ReroutingHop.question_id == Question.id)
        .where(ReroutingHop.to_user_id == departing_user_id)
        .distinct()
        .limit(20)
    )
    questions = [q for q in questions_result.scalars().all()]

    # Suggestion de successeurs : utilisateurs du même département avec compétences communes
    successors: list[HandoverSuggestion] = []
    if projects or questions:
        dept_result = await db.execute(select(User).where(User.id == departing_user_id))
        departing = dept_result.scalar_one_or_none()
        if departing and departing.department_id:
            candidates_result = await db.execute(
                select(User)
                .where(User.department_id == departing.department_id)
                .where(User.id != departing_user_id)
                .where(User.is_active == True)  # noqa: E712
                .limit(5)
            )
            for candidate in candidates_result.scalars():
                successors.append(
                    HandoverSuggestion(
                        user_id=candidate.id,
                        display_name=candidate.display_name,
                        match_score=0.0,  # Sera calculé par search_matching
                    )
                )

    return HandoverReport(
        departing_user_id=departing_user_id,
        projects_as_referent=projects,
        recurring_questions=questions,
        suggested_successors=successors,
        generated_at=datetime.now(timezone.utc),
    )
