"""Requêtes SQL du domaine questions_rerouting."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.auth_acl.models import SecurityGroup, UserGroup
from app.modules.auth_acl.services import sql_visible_question_filter
from app.modules.identity_org.models import Department, User
from app.modules.questions_rerouting.models import Question, QuestionReroute, QuestionVote


async def fetch_question_row(
    session: AsyncSession, question_id: uuid.UUID, viewer_id: uuid.UUID
) -> (
    tuple[
        Question,
        str | None,
        str | None,
        str | None,
        str | None,
        str | None,
        bool | None,
    ]
    | None
):
    author = aliased(User)
    init_ref = aliased(User)
    final_ref = aliased(User)
    stmt = (
        select(
            Question,
            author.full_name,
            Department.name,
            init_ref.full_name,
            final_ref.full_name,
            final_ref.email,
            QuestionVote.is_useful,
        )
        .outerjoin(author, author.id == Question.author_id)
        .outerjoin(Department, Department.id == Question.department_id)
        .outerjoin(init_ref, init_ref.id == Question.initial_referent_id)
        .outerjoin(final_ref, final_ref.id == Question.final_referent_id)
        .outerjoin(
            QuestionVote,
            (QuestionVote.question_id == Question.id) & (QuestionVote.user_id == viewer_id),
        )
        .where(Question.id == question_id)
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        return None
    return (row[0], row[1], row[2], row[3], row[4], row[5], row[6])


async def fetch_reroutes(
    session: AsyncSession, question_id: uuid.UUID
) -> list[tuple[QuestionReroute, str, str, str | None]]:
    frm = aliased(User)
    to = aliased(User)
    by = aliased(User)
    stmt = (
        select(QuestionReroute, frm.full_name, to.full_name, by.full_name)
        .join(frm, frm.id == QuestionReroute.from_user_id)
        .join(to, to.id == QuestionReroute.to_user_id)
        .outerjoin(by, by.id == QuestionReroute.redirected_by_id)
        .where(QuestionReroute.question_id == question_id)
        .order_by(QuestionReroute.step_order.asc())
    )
    return [(r[0], r[1], r[2], r[3]) for r in (await session.execute(stmt)).all()]


async def list_questions(
    session: AsyncSession,
    viewer_id: uuid.UUID,
    *,
    viewer_group_ids: Sequence[uuid.UUID] = (),
    mine: bool = False,
    targeted_to_me: bool = False,
    status: str | None = None,
    include_expired: bool = True,
    limit: int = 50,
) -> list[
    tuple[
        Question,
        str | None,
        str | None,
        str | None,
        str | None,
        str | None,
        bool | None,
        int,
    ]
]:
    author = aliased(User)
    init_ref = aliased(User)
    final_ref = aliased(User)
    reroute_sub = (
        select(
            QuestionReroute.question_id,
            func.count(QuestionReroute.id).label("rcount"),
        )
        .group_by(QuestionReroute.question_id)
        .subquery()
    )
    stmt = (
        select(
            Question,
            author.full_name,
            Department.name,
            init_ref.full_name,
            final_ref.full_name,
            final_ref.email,
            QuestionVote.is_useful,
            func.coalesce(reroute_sub.c.rcount, 0),
        )
        .outerjoin(author, author.id == Question.author_id)
        .outerjoin(Department, Department.id == Question.department_id)
        .outerjoin(init_ref, init_ref.id == Question.initial_referent_id)
        .outerjoin(final_ref, final_ref.id == Question.final_referent_id)
        .outerjoin(
            QuestionVote,
            (QuestionVote.question_id == Question.id) & (QuestionVote.user_id == viewer_id),
        )
        .outerjoin(reroute_sub, reroute_sub.c.question_id == Question.id)
        .where(
            sql_visible_question_filter(viewer_id, viewer_group_ids, for_similarity_search=False)
        )
    )
    if mine:
        stmt = stmt.where(Question.author_id == viewer_id)
    if targeted_to_me:
        stmt = stmt.where(Question.final_referent_id == viewer_id)
    if status:
        stmt = stmt.where(Question.status == status)
    if not include_expired:
        stmt = stmt.where(Question.is_expired.is_(False))
    stmt = stmt.order_by(Question.created_at.desc()).limit(limit)
    rows = (await session.execute(stmt)).all()
    return [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], int(r[7])) for r in rows]


async def get_max_step_order(session: AsyncSession, question_id: uuid.UUID) -> int:
    val = await session.scalar(
        select(func.coalesce(func.max(QuestionReroute.step_order), 0)).where(
            QuestionReroute.question_id == question_id
        )
    )
    return int(val or 0)


async def fetch_reroutes_for_questions(
    session: AsyncSession, question_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[QuestionReroute]]:
    if not question_ids:
        return {}
    stmt = (
        select(QuestionReroute)
        .where(QuestionReroute.question_id.in_(question_ids))
        .order_by(QuestionReroute.step_order.asc())
    )
    grouped: dict[uuid.UUID, list[QuestionReroute]] = {}
    for step in (await session.scalars(stmt)).all():
        grouped.setdefault(step.question_id, []).append(step)
    return grouped


async def fetch_group_code_map(session: AsyncSession) -> dict[uuid.UUID, str]:
    rows = (await session.execute(select(SecurityGroup.id, SecurityGroup.code))).all()
    return {r[0]: r[1] for r in rows}


async def fetch_existing_group_ids(
    session: AsyncSession, group_ids: Sequence[uuid.UUID]
) -> set[uuid.UUID]:
    if not group_ids:
        return set()
    rows = (
        await session.scalars(
            select(SecurityGroup.id).where(SecurityGroup.id.in_(list(dict.fromkeys(group_ids))))
        )
    ).all()
    return set(rows)


async def fetch_user_group_ids(session: AsyncSession, user_id: uuid.UUID) -> set[uuid.UUID]:
    rows = (
        await session.scalars(select(UserGroup.group_id).where(UserGroup.user_id == user_id))
    ).all()
    return set(rows)
