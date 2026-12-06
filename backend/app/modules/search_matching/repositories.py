"""Requêtes SQL hybrides (`pgvector` + `tsvector` + `pg_trgm`) avec pre-filtering ACL strict.

Invariant (backend/AGENTS.md) : `public_embedding` et `private_embedding` ne sont JAMAIS
référencées dans la même requête SQL.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth_acl.services import (
    sql_private_initiative_filter,
    sql_public_initiative_filter,
    sql_visible_question_filter,
)
from app.modules.identity_org.models import Department, JobDescription, User
from app.modules.initiatives.models import Initiative, InitiativeMember
from app.modules.questions_rerouting.models import Question, QuestionVote
from app.modules.skills_profile.models import Skill, UserSkill


def _normalized_ts_rank(tsv_col: object, query_text: str) -> object:
    """Rang lexical combinant stemmer français et mode simple (acronymes), borné dans [0, 1)."""
    q_fr = func.plainto_tsquery("french", query_text)
    q_simple = func.plainto_tsquery("simple", query_text)
    raw = func.coalesce(func.ts_rank_cd(tsv_col, q_fr), 0.0) + func.coalesce(
        func.ts_rank_cd(tsv_col, q_simple), 0.0
    )
    return raw / (raw + 0.35)


@dataclass(frozen=True)
class InitiativeMatchRow:
    user_id: uuid.UUID
    initiative_id: uuid.UUID
    title: str
    status: str
    visibility: str
    member_role: str
    updated_at: datetime
    vector_score: float
    lexical_score: float


@dataclass(frozen=True)
class SkillMatchRow:
    user_id: uuid.UUID
    skill_id: uuid.UUID
    skill_name: str
    synonyms: list[str]
    proficiency_level: int
    last_practiced_at: datetime
    vector_score: float
    lexical_score: float


@dataclass(frozen=True)
class JobMatchRow:
    user_id: uuid.UUID
    job_id: uuid.UUID
    job_title: str
    updated_at: datetime
    vector_score: float
    lexical_score: float


@dataclass(frozen=True)
class CandidateUserRow:
    user: User
    department_name: str
    job_title: str | None


@dataclass(frozen=True)
class QuestionMatchRow:
    question: Question
    final_ref_name: str | None
    final_ref_email: str | None
    final_ref_job_title: str | None
    final_ref_dept_name: str | None
    my_vote: bool | None
    vector_score: float
    lexical_score: float


async def list_candidate_users(
    session: AsyncSession,
    *,
    department_id: uuid.UUID | None = None,
    job_description_id: uuid.UUID | None = None,
    exclude_user_id: uuid.UUID | None = None,
) -> list[CandidateUserRow]:
    stmt = (
        select(User, Department.name, JobDescription.title)
        .join(Department, Department.id == User.department_id)
        .outerjoin(JobDescription, JobDescription.id == User.job_description_id)
        .where(User.is_active.is_(True))
    )
    if department_id is not None:
        stmt = stmt.where(User.department_id == department_id)
    if job_description_id is not None:
        stmt = stmt.where(User.job_description_id == job_description_id)
    if exclude_user_id is not None:
        stmt = stmt.where(User.id != exclude_user_id)
    rows = (await session.execute(stmt)).all()
    return [CandidateUserRow(user=r[0], department_name=r[1], job_title=r[2]) for r in rows]


async def score_public_initiatives(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    candidate_ids: Sequence[uuid.UUID],
) -> list[InitiativeMatchRow]:
    """Interroge UNIQUEMENT `public_embedding` et `public_tsv` (`public` & `summary_only`).

    Ne lit JAMAIS `full_description` ni `private_embedding` ni `private_tsv`.
    """
    if not candidate_ids:
        return []
    vec_expr = func.greatest(
        0.0, 1.0 - Initiative.public_embedding.cosine_distance(query_vector)
    ).label("vec_score")
    ts_expr = _normalized_ts_rank(Initiative.public_tsv, query_text)
    trgm_expr = func.coalesce(
        func.word_similarity(query_text, Initiative.title + " " + Initiative.public_summary), 0.0
    )
    lex_expr = func.greatest(ts_expr, trgm_expr).label("lex_score")

    stmt = (
        select(
            InitiativeMember.user_id,
            Initiative.id,
            Initiative.title,
            Initiative.status,
            Initiative.visibility,
            InitiativeMember.role,
            Initiative.updated_at,
            vec_expr,
            lex_expr,
        )
        .join(Initiative, Initiative.id == InitiativeMember.initiative_id)
        .where(
            sql_public_initiative_filter(),
            Initiative.public_embedding.is_not(None),
            Initiative.status != "pending_validation",
            InitiativeMember.user_id.in_(list(candidate_ids)),
        )
    )
    rows = (await session.execute(stmt)).all()
    return [
        InitiativeMatchRow(
            user_id=r[0],
            initiative_id=r[1],
            title=r[2],
            status=r[3],
            visibility=r[4],
            member_role=r[5],
            updated_at=r[6],
            vector_score=max(0.0, min(1.0, float(r[7] or 0.0))),
            lexical_score=max(0.0, min(1.0, float(r[8] or 0.0))),
        )
        for r in rows
    ]


async def score_private_initiatives(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    viewer_group_ids: Sequence[uuid.UUID],
    candidate_ids: Sequence[uuid.UUID],
) -> list[InitiativeMatchRow]:
    """Interroge UNIQUEMENT `private_embedding` et `private_tsv`, avec pre-filtering ACL strict."""
    if not viewer_group_ids or not candidate_ids:
        return []
    vec_expr = func.greatest(
        0.0, 1.0 - Initiative.private_embedding.cosine_distance(query_vector)
    ).label("vec_score")
    ts_expr = _normalized_ts_rank(Initiative.private_tsv, query_text)
    combined_priv = (
        Initiative.title
        + " "
        + Initiative.public_summary
        + " "
        + func.coalesce(Initiative.full_description, "")
    )
    trgm_expr = func.coalesce(func.word_similarity(query_text, combined_priv), 0.0)
    lex_expr = func.greatest(ts_expr, trgm_expr).label("lex_score")

    stmt = (
        select(
            InitiativeMember.user_id,
            Initiative.id,
            Initiative.title,
            Initiative.status,
            Initiative.visibility,
            InitiativeMember.role,
            Initiative.updated_at,
            vec_expr,
            lex_expr,
        )
        .join(Initiative, Initiative.id == InitiativeMember.initiative_id)
        .where(
            sql_private_initiative_filter(viewer_group_ids),
            Initiative.private_embedding.is_not(None),
            Initiative.status != "pending_validation",
            InitiativeMember.user_id.in_(list(candidate_ids)),
        )
    )
    rows = (await session.execute(stmt)).all()
    return [
        InitiativeMatchRow(
            user_id=r[0],
            initiative_id=r[1],
            title=r[2],
            status=r[3],
            visibility=r[4],
            member_role=r[5],
            updated_at=r[6],
            vector_score=max(0.0, min(1.0, float(r[7] or 0.0))),
            lexical_score=max(0.0, min(1.0, float(r[8] or 0.0))),
        )
        for r in rows
    ]


async def score_validated_skills(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    candidate_ids: Sequence[uuid.UUID],
) -> list[SkillMatchRow]:
    """Score uniquement les compétences validées et NON masquées (`is_hidden_by_user = false`)."""
    if not candidate_ids:
        return []
    vec_expr = func.greatest(0.0, 1.0 - Skill.embedding.cosine_distance(query_vector)).label(
        "vec_score"
    )
    ts_expr = _normalized_ts_rank(Skill.tsv, query_text)
    syn_text = Skill.name + " " + func.array_to_string(Skill.synonyms, " ")
    trgm_expr = func.coalesce(func.word_similarity(query_text, syn_text), 0.0)
    lex_expr = func.greatest(ts_expr, trgm_expr).label("lex_score")

    stmt = (
        select(
            UserSkill.user_id,
            Skill.id,
            Skill.name,
            Skill.synonyms,
            UserSkill.proficiency_level,
            UserSkill.last_practiced_at,
            vec_expr,
            lex_expr,
        )
        .join(Skill, Skill.id == UserSkill.skill_id)
        .where(
            UserSkill.user_id.in_(list(candidate_ids)),
            UserSkill.is_validated_by_user.is_(True),
            UserSkill.is_hidden_by_user.is_(False),
            Skill.embedding.is_not(None),
        )
    )
    rows = (await session.execute(stmt)).all()
    return [
        SkillMatchRow(
            user_id=r[0],
            skill_id=r[1],
            skill_name=r[2],
            synonyms=list(r[3] or []),
            proficiency_level=int(r[4]),
            last_practiced_at=r[5],
            vector_score=max(0.0, min(1.0, float(r[6] or 0.0))),
            lexical_score=max(0.0, min(1.0, float(r[7] or 0.0))),
        )
        for r in rows
    ]


async def score_job_descriptions(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    candidate_ids: Sequence[uuid.UUID],
) -> list[JobMatchRow]:
    if not candidate_ids:
        return []
    vec_expr = func.greatest(
        0.0, 1.0 - JobDescription.embedding.cosine_distance(query_vector)
    ).label("vec_score")
    ts_expr = _normalized_ts_rank(JobDescription.tsv, query_text)
    trgm_expr = func.coalesce(
        func.word_similarity(query_text, JobDescription.title + " " + JobDescription.summary), 0.0
    )
    lex_expr = func.greatest(ts_expr, trgm_expr).label("lex_score")

    stmt = (
        select(
            User.id,
            JobDescription.id,
            JobDescription.title,
            JobDescription.updated_at,
            vec_expr,
            lex_expr,
        )
        .join(JobDescription, JobDescription.id == User.job_description_id)
        .where(
            User.id.in_(list(candidate_ids)),
            JobDescription.embedding.is_not(None),
        )
    )
    rows = (await session.execute(stmt)).all()
    return [
        JobMatchRow(
            user_id=r[0],
            job_id=r[1],
            job_title=r[2],
            updated_at=r[3],
            vector_score=max(0.0, min(1.0, float(r[4] or 0.0))),
            lexical_score=max(0.0, min(1.0, float(r[5] or 0.0))),
        )
        for r in rows
    ]


async def search_similar_questions(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    viewer_id: uuid.UUID,
    viewer_group_ids: Sequence[uuid.UUID] = (),
    include_expired: bool = True,
    limit: int = 20,
) -> list[QuestionMatchRow]:
    vec_expr = func.greatest(0.0, 1.0 - Question.embedding.cosine_distance(query_vector)).label(
        "vec_score"
    )
    ts_expr = _normalized_ts_rank(Question.tsv, query_text)
    trgm_expr = func.coalesce(func.word_similarity(query_text, Question.question_text), 0.0)
    lex_expr = func.greatest(ts_expr, trgm_expr).label("lex_score")

    stmt = (
        select(
            Question,
            User.full_name,
            User.email,
            JobDescription.title,
            Department.name,
            QuestionVote.is_useful,
            vec_expr,
            lex_expr,
        )
        .outerjoin(User, User.id == Question.final_referent_id)
        .outerjoin(JobDescription, JobDescription.id == User.job_description_id)
        .outerjoin(Department, Department.id == User.department_id)
        .outerjoin(
            QuestionVote,
            (QuestionVote.question_id == Question.id) & (QuestionVote.user_id == viewer_id),
        )
        .where(
            Question.embedding.is_not(None),
            sql_visible_question_filter(viewer_id, viewer_group_ids, for_similarity_search=True),
        )
    )
    if not include_expired:
        stmt = stmt.where(Question.is_expired.is_(False))
    stmt = stmt.order_by(vec_expr.desc()).limit(limit)
    rows = (await session.execute(stmt)).all()
    return [
        QuestionMatchRow(
            question=r[0],
            final_ref_name=r[1],
            final_ref_email=r[2],
            final_ref_job_title=r[3],
            final_ref_dept_name=r[4],
            my_vote=r[5],
            vector_score=max(0.0, min(1.0, float(r[6] or 0.0))),
            lexical_score=max(0.0, min(1.0, float(r[7] or 0.0))),
        )
        for r in rows
    ]
