"""
Routeur API — domaine questions & rerouting.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db_session
from app.modules.questions_rerouting.schemas import (
    QuestionCreate,
    QuestionDTO,
    ResolutionCreate,
    ResolutionDTO,
    RerouteRequest,
    ReroutingHopDTO,
    UsefulnessFeedback,
)
from app.modules.questions_rerouting.service import (
    add_resolution,
    create_question,
    get_question,
    get_rerouting_chain,
    mark_useful,
    reroute_question,
)

router = APIRouter(prefix="/api/v1/questions", tags=["questions"])


@router.post("", response_model=QuestionDTO)
async def post_question(
    data: QuestionCreate,
    db: AsyncSession = Depends(get_db_session),
    author_id: uuid.UUID = Depends(lambda: uuid.uuid4()),  # Remplacé par auth
) -> QuestionDTO:
    return await create_question(db, author_id, data)


@router.get("/{question_id}", response_model=QuestionDTO)
async def get_question_route(
    question_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
) -> QuestionDTO:
    return await get_question(db, question_id)


@router.post("/reroute", response_model=ReroutingHopDTO)
async def reroute(
    data: RerouteRequest,
    db: AsyncSession = Depends(get_db_session),
    requester_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> ReroutingHopDTO:
    return await reroute_question(db, requester_id, data)


@router.get("/{question_id}/chain", response_model=list[ReroutingHopDTO])
async def get_chain(
    question_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
) -> list[ReroutingHopDTO]:
    return await get_rerouting_chain(db, question_id)


@router.post("/feedback", response_model=QuestionDTO)
async def feedback(
    data: UsefulnessFeedback,
    db: AsyncSession = Depends(get_db_session),
    user_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> QuestionDTO:
    return await mark_useful(db, user_id, data)


@router.post("/{question_id}/resolution", response_model=ResolutionDTO)
async def resolve(
    question_id: uuid.UUID,
    data: ResolutionCreate,
    db: AsyncSession = Depends(get_db_session),
    resolver_id: uuid.UUID = Depends(lambda: uuid.uuid4()),
) -> ResolutionDTO:
    return await add_resolution(db, question_id, resolver_id, data)
