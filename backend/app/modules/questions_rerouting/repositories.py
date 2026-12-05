"""Requêtes SQL du domaine questions_rerouting."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.questions_rerouting.models import Question, ReroutingHop


async def create_question(
    session: AsyncSession,
    *,
    author_id: uuid.UUID,
    text: str,
    is_temporary: bool,
    expires_at: datetime | None,
) -> Question:
    q = Question(
        author_id=author_id, question_text=text, is_temporary=is_temporary, expires_at=expires_at
    )
    session.add(q)
    await session.flush()
    return q


async def get_question(session: AsyncSession, qid: uuid.UUID) -> Question | None:
    return (await session.execute(select(Question).where(Question.id == qid))).scalar_one_or_none()


async def list_questions(
    session: AsyncSession, *, author_id: uuid.UUID | None = None, limit: int = 50
) -> list[Question]:
    stmt = select(Question).order_by(Question.created_at.desc()).limit(limit)
    if author_id is not None:
        stmt = stmt.where(Question.author_id == author_id)
    return list((await session.execute(stmt)).scalars().all())


async def add_hop(
    session: AsyncSession,
    *,
    question_id: uuid.UUID,
    from_user_id: uuid.UUID,
    to_user_id: uuid.UUID,
    hop_order: int,
) -> ReroutingHop:
    hop = ReroutingHop(
        question_id=question_id,
        from_user_id=from_user_id,
        to_user_id=to_user_id,
        hop_order=hop_order,
    )
    session.add(hop)
    await session.flush()
    return hop


async def set_feedback(
    session: AsyncSession, hop_id: uuid.UUID, feedback: str
) -> ReroutingHop | None:
    hop = (
        await session.execute(select(ReroutingHop).where(ReroutingHop.id == hop_id))
    ).scalar_one_or_none()
    if hop:
        hop.feedback = feedback
        await session.flush()
    return hop
