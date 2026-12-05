"""Requêtes SQL du domaine search_matching — pgvector HNSW + lexical, avec pre-filtering ACL.

Règle absolue : `public_embedding` et `private_embedding` ne sont JAMAIS dans la même requête.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity_org.models import Department, JobProfile, User


@dataclass(frozen=True)
class CandidateRow:
    user: User
    department_name: str | None
    job_title: str | None


@dataclass(frozen=True)
class InitiativeMatchRow:
    user_id: uuid.UUID
    initiative_id: uuid.UUID
    title: str
    member_role: str
    status: str
    visibility: str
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
    last_practiced_at: datetime | None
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


async def list_candidate_users(
    session: AsyncSession,
    *,
    department_id: uuid.UUID | None,
    job_description_id: uuid.UUID | None,
    exclude_user_id: uuid.UUID,
) -> list[CandidateRow]:
    """Candidats actifs (hors demandeur), avec eager loading pour éviter le N+1."""
    stmt = (
        select(User, Department.name, JobProfile.title)
        .outerjoin(Department, User.department_id == Department.id)
        .outerjoin(JobProfile, User.job_profile_id == JobProfile.id)
        .where(User.is_active.is_(True), User.id != exclude_user_id)
    )
    if department_id is not None:
        stmt = stmt.where(User.department_id == department_id)
    if job_description_id is not None:
        stmt = stmt.where(User.job_profile_id == job_description_id)
    result = await session.execute(stmt)
    rows = result.all()
    return [CandidateRow(user=u, department_name=dn, job_title=jt) for u, dn, jt in rows]


async def score_public_initiatives(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    candidate_ids: list[uuid.UUID],
) -> list[InitiativeMatchRow]:
    """Recherche vectorielle+lexicale sur l'index PUBLIC uniquement (pre-filtré ACL)."""
    if not candidate_ids:
        return []
    vec_str = "[" + ",".join(str(v) for v in query_vector) + "]"
    stmt = text("""
        SELECT im.user_id, i.id AS initiative_id, i.title, im.member_role,
               i.status, i.visibility, i.updated_at,
               1 - (i.public_embedding <=> CAST(:vec AS vector)) AS vector_score,
               similarity(i.title || ' ' || i.public_summary, :q) AS lexical_score
        FROM initiatives i
        JOIN initiative_members im ON im.initiative_id = i.id
        WHERE im.user_id = ANY(CAST(:cids AS uuid[]))
          AND i.public_embedding IS NOT NULL
          AND i.visibility IN ('public', 'summary_only')
        ORDER BY i.public_embedding <=> CAST(:vec AS vector)
        LIMIT 200
    """).bindparams(vec=vec_str, q=query_text, cids=candidate_ids)
    rows = (await session.execute(stmt)).fetchall()
    return [
        InitiativeMatchRow(
            user_id=r.user_id,
            initiative_id=r.initiative_id,
            title=r.title,
            member_role=r.member_role,
            status=r.status,
            visibility=r.visibility,
            updated_at=r.updated_at,
            vector_score=float(r.vector_score),
            lexical_score=float(r.lexical_score),
        )
        for r in rows
    ]


async def score_private_initiatives(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    viewer_group_ids: list[uuid.UUID],
    candidate_ids: list[uuid.UUID],
) -> list[InitiativeMatchRow]:
    """Recherche sur l'index PRIVÉ — pre-filtré strictement par les groupes du viewer."""
    if not candidate_ids or not viewer_group_ids:
        return []
    vec_str = "[" + ",".join(str(v) for v in query_vector) + "]"
    stmt = text("""
        SELECT im.user_id, i.id AS initiative_id, i.title, im.member_role,
               i.status, i.visibility, i.updated_at,
               1 - (i.private_embedding <=> CAST(:vec AS vector)) AS vector_score,
               similarity(i.title || ' ' || i.public_summary, :q) AS lexical_score
        FROM initiatives i
        JOIN initiative_members im ON im.initiative_id = i.id
        WHERE im.user_id = ANY(CAST(:cids AS uuid[]))
          AND i.private_embedding IS NOT NULL
          AND i.visibility IN ('summary_only', 'restricted')
          AND i.allowed_group_ids && CAST(:gids AS uuid[])
        ORDER BY i.private_embedding <=> CAST(:vec AS vector)
        LIMIT 200
    """).bindparams(vec=vec_str, q=query_text, cids=candidate_ids, gids=viewer_group_ids)
    rows = (await session.execute(stmt)).fetchall()
    return [
        InitiativeMatchRow(
            user_id=r.user_id,
            initiative_id=r.initiative_id,
            title=r.title,
            member_role=r.member_role,
            status=r.status,
            visibility=r.visibility,
            updated_at=r.updated_at,
            vector_score=float(r.vector_score),
            lexical_score=float(r.lexical_score),
        )
        for r in rows
    ]


async def score_validated_skills(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    candidate_ids: list[uuid.UUID],
) -> list[SkillMatchRow]:
    if not candidate_ids:
        return []
    vec_str = "[" + ",".join(str(v) for v in query_vector) + "]"
    stmt = text("""
        SELECT us.user_id, s.id AS skill_id, s.name AS skill_name, s.synonyms,
               us.proficiency_level, us.last_practiced_at,
               1 - (s.embedding <=> CAST(:vec AS vector)) AS vector_score,
               similarity(s.name, :q) AS lexical_score
        FROM user_skills us
        JOIN skills s ON s.id = us.skill_id
        WHERE us.user_id = ANY(CAST(:cids AS uuid[]))
          AND us.validation_status = 'validated'
          AND s.embedding IS NOT NULL
        ORDER BY s.embedding <=> CAST(:vec AS vector)
        LIMIT 200
    """).bindparams(vec=vec_str, q=query_text, cids=candidate_ids)
    rows = (await session.execute(stmt)).fetchall()
    return [
        SkillMatchRow(
            user_id=r.user_id,
            skill_id=r.skill_id,
            skill_name=r.skill_name,
            synonyms=list(r.synonyms or []),
            proficiency_level=r.proficiency_level,
            last_practiced_at=r.last_practiced_at,
            vector_score=float(r.vector_score),
            lexical_score=float(r.lexical_score),
        )
        for r in rows
    ]


async def score_job_descriptions(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    candidate_ids: list[uuid.UUID],
) -> list[JobMatchRow]:
    if not candidate_ids:
        return []
    vec_str = "[" + ",".join(str(v) for v in query_vector) + "]"
    stmt = text("""
        SELECT u.id AS user_id, jp.id AS job_id, jp.title AS job_title, jp.updated_at,
               1 - (jp.embedding <=> CAST(:vec AS vector)) AS vector_score,
               similarity(jp.title || ' ' || jp.summary, :q) AS lexical_score
        FROM users u
        JOIN job_profiles jp ON jp.id = u.job_profile_id
        WHERE u.id = ANY(CAST(:cids AS uuid[]))
          AND jp.embedding IS NOT NULL
        ORDER BY jp.embedding <=> CAST(:vec AS vector)
        LIMIT 100
    """).bindparams(vec=vec_str, q=query_text, cids=candidate_ids)
    rows = (await session.execute(stmt)).fetchall()
    return [
        JobMatchRow(
            user_id=r.user_id,
            job_id=r.job_id,
            job_title=r.job_title,
            updated_at=r.updated_at,
            vector_score=float(r.vector_score),
            lexical_score=float(r.lexical_score),
        )
        for r in rows
    ]


async def search_similar_questions(
    session: AsyncSession,
    *,
    query_vector: list[float],
    query_text: str,
    limit: int = 25,
) -> list[tuple[uuid.UUID, str, float, float, int, bool, datetime | None, datetime]]:
    """Questions similaires (vectoriel + lexical) — pas de données classifiées ici."""
    vec_str = "[" + ",".join(str(v) for v in query_vector) + "]"
    stmt = text("""
        SELECT q.id, q.question_text,
               1 - (q.embedding <=> CAST(:vec AS vector)) AS vector_score,
               similarity(q.question_text, :q) AS lexical_score,
               q.usefulness_score, q.is_temporary, q.expires_at, q.created_at
        FROM questions q
        WHERE q.embedding IS NOT NULL
        ORDER BY q.embedding <=> CAST(:vec AS vector)
        LIMIT :lim
    """).bindparams(vec=vec_str, q=query_text, lim=limit)
    rows = (await session.execute(stmt)).fetchall()
    return [
        (
            r.id,
            r.question_text,
            float(r.vector_score),
            float(r.lexical_score),
            r.usefulness_score,
            r.is_temporary,
            r.expires_at,
            r.created_at,
        )
        for r in rows
    ]
