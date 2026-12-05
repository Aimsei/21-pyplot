"""
Service skills_profile — gestion du référentiel de compétences et du lien utilisateur/compétences.

Gère la validation 1-clic, le droit à l'oubli métier (masquage) et le découplage confidentialité.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.core.logging import get_logger
from app.db.models import Skill, SkillValidationStatus, User, UserSkill
from app.modules.skills_profile.schemas import (
    SkillCreate,
    SkillDTO,
    UserSkillDTO,
    ValidateSkillRequest,
)

logger = get_logger(__name__)


async def list_skills(db: AsyncSession, category: str | None = None) -> list[SkillDTO]:
    stmt = select(Skill)
    if category:
        stmt = stmt.where(Skill.category == category)
    result = await db.execute(stmt.order_by(Skill.name))
    return [
        SkillDTO(id=s.id, name=s.name, category=s.category, synonyms=s.synonyms or [])
        for s in result.scalars()
    ]


async def create_skill(db: AsyncSession, data: SkillCreate) -> SkillDTO:
    existing = await db.execute(select(Skill).where(Skill.name == data.name))
    if existing.scalar_one_or_none() is not None:
        raise ConflictError(f"La compétence '{data.name}' existe déjà")
    skill = Skill(name=data.name, category=data.category, synonyms=data.synonyms)
    db.add(skill)
    await db.flush()
    logger.info("skill_created", skill_id=str(skill.id), name=skill.name)
    return SkillDTO(id=skill.id, name=skill.name, category=skill.category, synonyms=skill.synonyms)


async def get_user_skills(
    db: AsyncSession, user_id: uuid.UUID, include_masked: bool = False
) -> list[UserSkillDTO]:
    """Retourne les compétences d'un utilisateur.

    Par défaut, exclut les compétences masquées (droit à l'oubli métier).
    """
    stmt = (
        select(UserSkill, Skill)
        .join(Skill, UserSkill.skill_id == Skill.id)
        .where(UserSkill.user_id == user_id)
    )
    if not include_masked:
        stmt = stmt.where(UserSkill.validation_status != SkillValidationStatus.MASKED)
    result = await db.execute(stmt)
    return [
        UserSkillDTO(
            id=us.id,
            skill_id=skill.id,
            skill_name=skill.name,
            validation_status=us.validation_status,
            validated_at=us.validated_at,
        )
        for us, skill in result.all()
    ]


async def validate_or_mask_skill(
    db: AsyncSession, user_id: uuid.UUID, skill_id: uuid.UUID, request: ValidateSkillRequest
) -> UserSkillDTO:
    """Validation 1-clic ou masquage définitif d'une compétence inférée."""
    result = await db.execute(
        select(UserSkill, Skill)
        .join(Skill, UserSkill.skill_id == Skill.id)
        .where(UserSkill.user_id == user_id, UserSkill.skill_id == skill_id)
    )
    row = result.one_or_none()
    if row is None:
        raise NotFoundError(f"Compétence {skill_id} non trouvée pour l'utilisateur {user_id}")
    user_skill, skill = row

    if request.action == "validate":
        user_skill.validation_status = SkillValidationStatus.VALIDATED
        user_skill.validated_at = datetime.now(timezone.utc)
    elif request.action == "mask":
        user_skill.validation_status = SkillValidationStatus.MASKED

    await db.flush()
    logger.info(
        "skill_status_updated",
        user_id=str(user_id), skill=skill.name, status=user_skill.validation_status.value,
    )
    return UserSkillDTO(
        id=user_skill.id,
        skill_id=skill.id,
        skill_name=skill.name,
        validation_status=user_skill.validation_status,
        validated_at=user_skill.validated_at,
    )


async def add_inferred_skill(
    db: AsyncSession, user_id: uuid.UUID, skill_id: uuid.UUID
) -> UserSkillDTO:
    """Ajoute une compétence inférée par un connecteur (statut PENDING)."""
    result = await db.execute(select(User).where(User.id == user_id))
    if result.scalar_one_or_none() is None:
        raise NotFoundError(f"Utilisateur {user_id} introuvable")
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = result.scalar_one_or_none()
    if skill is None:
        raise NotFoundError(f"Compétence {skill_id} introuvable")

    existing = await db.execute(
        select(UserSkill).where(
            UserSkill.user_id == user_id, UserSkill.skill_id == skill_id
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise ConflictError("Cette compétence est déjà associée à l'utilisateur")

    user_skill = UserSkill(
        user_id=user_id,
        skill_id=skill_id,
        validation_status=SkillValidationStatus.PENDING,
    )
    db.add(user_skill)
    await db.flush()
    return UserSkillDTO(
        id=user_skill.id,
        skill_id=skill.id,
        skill_name=skill.name,
        validation_status=user_skill.validation_status,
    )
