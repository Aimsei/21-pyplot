"""Services du domaine questions_rerouting."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.core.errors import NotFoundError
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.questions_rerouting import repositories
from app.modules.questions_rerouting.models import Question
from app.modules.questions_rerouting.schemas import FeedbackIn, QuestionCreateIn, QuestionOut


def _is_expired(expires_at: datetime | None, now: datetime) -> bool:
    return expires_at is not None and expires_at <= now


def _to_out(q: Question, now: datetime) -> QuestionOut:
    return QuestionOut(
        id=q.id,
        question_text=q.question_text,
        status=q.status,
        usefulness_score=q.usefulness_score,
        is_temporary=q.is_temporary,
        expires_at=q.expires_at,
        is_expired=_is_expired(q.expires_at, now),
        created_at=q.created_at,
    )


async def create_question(
    session: AsyncSession, rcfg: RuntimeConfig, user: AuthenticatedUser, payload: QuestionCreateIn
) -> QuestionOut:
    expires_at = None
    if payload.is_temporary:
        expires_at = datetime.now(UTC) + timedelta(days=rcfg.questions.default_temporary_ttl_days)
    q = await repositories.create_question(
        session,
        author_id=user.id,
        text=payload.question_text,
        is_temporary=payload.is_temporary,
        expires_at=expires_at,
    )
    return _to_out(q, datetime.now(UTC))


async def list_questions(
    session: AsyncSession, user: AuthenticatedUser, *, mine_only: bool = False
) -> list[QuestionOut]:
    now = datetime.now(UTC)
    qs = await repositories.list_questions(session, author_id=user.id if mine_only else None)
    return [_to_out(q, now) for q in qs]


async def submit_feedback(
    session: AsyncSession, user: AuthenticatedUser, payload: FeedbackIn
) -> None:
    hop = await repositories.set_feedback(session, payload.hop_id, payload.feedback)
    if hop is None:
        raise NotFoundError("Hop de rerouting introuvable.")
