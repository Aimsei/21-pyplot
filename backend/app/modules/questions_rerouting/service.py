"""
Service questions_rerouting — parcours complet "J'ai une question",
chaîne de rerouting, score d'utilité et comptes-rendus libres.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_config
from app.core.errors import ForbiddenError, NotFoundError
from app.core.logging import get_logger
from app.db.models import (
    Question,
    QuestionResolution,
    QuestionStatus,
    ReroutingHop,
    ResolutionStatus,
    User,
)
from app.modules.questions_rerouting.schemas import (
    QuestionCreate,
    QuestionDTO,
    ResolutionCreate,
    ResolutionDTO,
    RerouteRequest,
    ReroutingHopDTO,
    UsefulnessFeedback,
)

logger = get_logger(__name__)


async def create_question(
    db: AsyncSession, author_id: uuid.UUID, data: QuestionCreate
) -> QuestionDTO:
    """Enregistre une question avec gestion de la temporalité."""
    config = get_config()
    ttl = data.ttl_days or config.compliance.get("temporary_question_default_ttl_days", 90)
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=ttl)
        if data.is_temporary
        else None
    )
    question = Question(
        author_id=author_id,
        content=data.content,
        status=QuestionStatus.TEMPORARY if data.is_temporary else QuestionStatus.FROZEN,
        expires_at=expires_at,
    )
    db.add(question)
    await db.flush()
    logger.info("question_created", question_id=str(question.id), author_id=str(author_id))
    return QuestionDTO(
        id=question.id, author_id=question.author_id, content=question.content,
        status=question.status, expires_at=question.expires_at,
        utility_score=question.utility_score, created_at=question.created_at,
    )


async def get_question(db: AsyncSession, question_id: uuid.UUID) -> QuestionDTO:
    result = await db.execute(select(Question).where(Question.id == question_id))
    q = result.scalar_one_or_none()
    if q is None:
        raise NotFoundError(f"Question {question_id} introuvable")
    return QuestionDTO(
        id=q.id, author_id=q.author_id, content=q.content, status=q.status,
        expires_at=q.expires_at, utility_score=q.utility_score, created_at=q.created_at,
    )


async def reroute_question(
    db: AsyncSession, requester_id: uuid.UUID, data: RerouteRequest
) -> ReroutingHopDTO:
    """Enregistre un saut de rerouting A -> B.

    Le demandeur ou l'expert sollicité peut signaler un mauvais routage.
    """
    result = await db.execute(select(Question).where(Question.id == data.question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise NotFoundError(f"Question {data.question_id} introuvable")

    # Le demandeur doit être l'auteur de la question ou l'expert sollicité
    if requester_id != question.author_id and requester_id != data.from_user_id:
        raise ForbiddenError("Seul le demandeur ou l'expert sollicité peut rediriger")

    # Déterminer l'ordre du hop
    count_result = await db.execute(
        select(ReroutingHop).where(ReroutingHop.question_id == data.question_id)
    )
    hop_order = len(count_result.scalars().all()) + 1

    hop = ReroutingHop(
        question_id=data.question_id,
        from_user_id=data.from_user_id,
        to_user_id=data.to_user_id,
        hop_order=hop_order,
    )
    db.add(hop)
    await db.flush()
    logger.info(
        "question_rerouted",
        question_id=str(data.question_id),
        hop_order=hop_order,
        to_user_id=str(data.to_user_id),
    )
    return ReroutingHopDTO(
        id=hop.id, from_user_id=hop.from_user_id, to_user_id=hop.to_user_id, hop_order=hop.hop_order,
    )


async def get_rerouting_chain(
    db: AsyncSession, question_id: uuid.UUID
) -> list[ReroutingHopDTO]:
    result = await db.execute(
        select(ReroutingHop)
        .where(ReroutingHop.question_id == question_id)
        .order_by(ReroutingHop.hop_order)
    )
    return [
        ReroutingHopDTO(
            id=h.id, from_user_id=h.from_user_id, to_user_id=h.to_user_id, hop_order=h.hop_order
        )
        for h in result.scalars()
    ]


async def mark_useful(
    db: AsyncSession, user_id: uuid.UUID, feedback: UsefulnessFeedback
) -> QuestionDTO:
    """Retour binaire 'Utile' — fait remonter les questions passées pertinentes."""
    result = await db.execute(select(Question).where(Question.id == feedback.question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise NotFoundError(f"Question {feedback.question_id} introuvable")
    question.utility_score += 1 if feedback.useful else -1
    await db.flush()
    return QuestionDTO(
        id=question.id, author_id=question.author_id, content=question.content,
        status=question.status, expires_at=question.expires_at,
        utility_score=question.utility_score, created_at=question.created_at,
    )


async def add_resolution(
    db: AsyncSession, question_id: uuid.UUID, resolver_id: uuid.UUID, data: ResolutionCreate
) -> ResolutionDTO:
    """Compte-rendu de résolution saisi exclusivement par le demandeur."""
    result = await db.execute(select(Question).where(Question.id == question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise NotFoundError(f"Question {question_id} introuvable")
    if resolver_id != question.author_id:
        raise ForbiddenError("Seul le demandeur peut saisir le compte-rendu de résolution")

    resolution = QuestionResolution(
        question_id=question_id,
        status=data.status,
        free_text=data.free_text,
        links=data.links,
        attachments=data.attachments,
        resolved_by_id=resolver_id,
    )
    db.add(resolution)
    await db.flush()
    logger.info("resolution_added", question_id=str(question_id), status=data.status.value)
    return ResolutionDTO(
        id=resolution.id, question_id=resolution.question_id, status=resolution.status,
        free_text=resolution.free_text, links=resolution.links, created_at=resolution.created_at,
    )


async def get_rerouting_signals(
    db: AsyncSession, user_id: uuid.UUID
) -> dict[str, float]:
    """Calcule les signaux de renforcement pour le scoring (bonus/malus).

    Positif pour le référent final, négatif pour les intermédiaires mal tagués.
    """
    # Compte les hops où l'utilisateur est la cible finale
    final_hops = await db.execute(
        select(ReroutingHop.to_user_id, func.count())
        .group_by(ReroutingHop.to_user_id)
        .where(ReroutingHop.to_user_id == user_id)
    )
    final_count = final_hops.scalar() or 0

    # Compte les hops où l'utilisateur était un intermédiaire (from != auteur)
    intermediate = await db.execute(
        select(ReroutingHop).where(ReroutingHop.from_user_id == user_id)
    )
    intermediate_count = len(intermediate.scalars().all())

    bonus = min(final_count * 0.1, 1.0)       # Bonus capé à +1.0
    malus = min(intermediate_count * 0.05, 0.5)  # Malus capé à -0.5
    return {"bonus": round(bonus, 3), "malus": round(malus, 3)}
