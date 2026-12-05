"""Routes du domaine questions_rerouting."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps_auth import CurrentUser
from app.core.deps import DbSession, RuntimeDep
from app.modules.questions_rerouting.schemas import (
    FeedbackIn,
    QuestionCreateIn,
    QuestionOut,
)
from app.modules.questions_rerouting.services import (
    create_question,
    list_questions,
    submit_feedback,
)

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("", response_model=list[QuestionOut])
async def list_all(db: DbSession, user: CurrentUser, mine_only: bool = False) -> list[QuestionOut]:
    return await list_questions(db, user, mine_only=mine_only)


@router.post("", response_model=QuestionOut, status_code=201)
async def create(
    db: DbSession, rcfg: RuntimeDep, user: CurrentUser, payload: QuestionCreateIn
) -> QuestionOut:
    return await create_question(db, rcfg, user, payload)


@router.post("/feedback", status_code=204)
async def feedback(db: DbSession, user: CurrentUser, payload: FeedbackIn) -> None:
    await submit_feedback(db, user, payload)
