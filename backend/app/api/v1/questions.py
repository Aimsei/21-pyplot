"""Routes Questions, Votes, Clôture libre, Rerouting et Sollicitations."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.core.deps import (
    get_current_user,
    get_db_session,
    get_embeddings_client,
    get_runtime_config,
)
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.questions_rerouting import services as q_services
from app.modules.questions_rerouting.schemas import (
    QuestionCreateIn,
    QuestionDetailOut,
    QuestionOut,
    QuestionResolveIn,
    QuestionVoteIn,
    RerouteCreateIn,
)
from app.modules.shield_fairness import services as shield_services
from app.modules.shield_fairness.schemas import (
    SolicitationCreateIn,
    SolicitationFeedbackIn,
    SolicitationOut,
)

router = APIRouter(tags=["questions_rerouting"])


@router.post("/questions", response_model=QuestionDetailOut, status_code=status.HTTP_201_CREATED)
async def create_question(
    payload: QuestionCreateIn,
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> QuestionDetailOut:
    return await q_services.create_question_with_solicitation(
        session, embeddings, runtime_cfg, current_user, payload
    )


@router.get("/questions", response_model=list[QuestionOut])
async def list_questions(
    mine: bool = Query(default=False),
    targeted_to_me: bool = Query(default=False),
    question_status: str | None = Query(default=None, alias="status"),
    include_expired: bool = Query(default=True),
    session: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[QuestionOut]:
    return await q_services.list_questions(
        session,
        current_user,
        mine=mine,
        targeted_to_me=targeted_to_me,
        status=question_status,
        include_expired=include_expired,
    )


@router.get("/questions/{question_id}", response_model=QuestionDetailOut)
async def get_question(
    question_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> QuestionDetailOut:
    return await q_services.get_question_detail(session, runtime_cfg, current_user, question_id)


@router.post("/questions/{question_id}/vote", response_model=QuestionDetailOut)
async def vote_question(
    question_id: uuid.UUID,
    payload: QuestionVoteIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> QuestionDetailOut:
    return await q_services.vote_question(
        session, runtime_cfg, current_user, question_id, is_useful=payload.is_useful
    )


@router.post("/questions/{question_id}/resolve", response_model=QuestionDetailOut)
async def resolve_question(
    question_id: uuid.UUID,
    payload: QuestionResolveIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> QuestionDetailOut:
    return await q_services.resolve_question(
        session, runtime_cfg, current_user, question_id, payload
    )


@router.post("/questions/{question_id}/reroute", response_model=QuestionDetailOut)
async def reroute_question(
    question_id: uuid.UUID,
    payload: RerouteCreateIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> QuestionDetailOut:
    return await q_services.reroute_question(
        session, runtime_cfg, current_user, question_id, payload
    )


@router.get("/solicitations/mine", response_model=list[SolicitationOut])
async def my_solicitations(
    session: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[SolicitationOut]:
    return await shield_services.list_my_solicitations(session, current_user)


@router.post("/solicitations", response_model=SolicitationOut, status_code=status.HTTP_201_CREATED)
async def create_solicitation(
    payload: SolicitationCreateIn,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> SolicitationOut:
    return await shield_services.create_direct_solicitation(
        session, runtime_cfg, current_user, payload
    )


@router.post("/solicitations/{solicitation_id}/feedback", response_model=SolicitationOut)
async def feedback_solicitation(
    solicitation_id: uuid.UUID,
    payload: SolicitationFeedbackIn,
    session: AsyncSession = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> SolicitationOut:
    return await shield_services.record_solicitation_feedback(
        session, current_user, solicitation_id, was_useful=payload.was_useful
    )
