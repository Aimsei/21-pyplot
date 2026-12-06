"""Requêtes SQL du domaine initiatives — SÉPARATION STRICTE public_embedding / private_embedding.

Invariant (backend/AGENTS.md) : aucune requête SQL ne référence à la fois
`public_embedding` et `private_embedding`.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.auth_acl.models import SecurityGroup
from app.modules.auth_acl.services import (
    sql_private_initiative_filter,
    sql_public_initiative_filter,
    sql_visible_initiative_filter,
)
from app.modules.identity_org.models import Department, JobDescription, User
from app.modules.initiatives.models import (
    Initiative,
    InitiativeLink,
    InitiativeMember,
    InitiativeSkill,
)
from app.modules.skills_profile.models import Skill, UserSkill


async def search_public_similarity(
    session: AsyncSession,
    *,
    query_vector: list[float],
    include_archived: bool,
    exclude_id: uuid.UUID | None,
    min_score: float,
    limit: int = 12,
) -> list[tuple[Initiative, str, str, float]]:
    """Recherche vectorielle sur `public_embedding` UNIQUEMENT (`public` et `summary_only`)."""
    sim_expr = (1.0 - Initiative.public_embedding.cosine_distance(query_vector)).label("sim")
    creator = aliased(User)
    stmt = (
        select(Initiative, Department.name, creator.full_name, sim_expr)
        .join(Department, Department.id == Initiative.department_id)
        .join(creator, creator.id == Initiative.created_by)
        .where(
            sql_public_initiative_filter(),
            Initiative.public_embedding.is_not(None),
        )
    )
    if not include_archived:
        stmt = stmt.where(Initiative.status != "archived")
    if exclude_id is not None:
        stmt = stmt.where(Initiative.id != exclude_id)
    stmt = stmt.order_by(sim_expr.desc()).limit(limit)
    rows = (await session.execute(stmt)).all()
    return [
        (r[0], r[1], r[2], max(0.0, min(1.0, float(r[3]))))
        for r in rows
        if float(r[3]) >= min_score
    ]


async def search_private_similarity(
    session: AsyncSession,
    *,
    query_vector: list[float],
    viewer_group_ids: Sequence[uuid.UUID],
    include_archived: bool,
    exclude_id: uuid.UUID | None,
    min_score: float,
    limit: int = 12,
) -> list[tuple[Initiative, str, str, float]]:
    """Recherche vectorielle sur `private_embedding` UNIQUEMENT, pré-filtrée par ACL."""
    if not viewer_group_ids:
        return []
    sim_expr = (1.0 - Initiative.private_embedding.cosine_distance(query_vector)).label("sim")
    creator = aliased(User)
    stmt = (
        select(Initiative, Department.name, creator.full_name, sim_expr)
        .join(Department, Department.id == Initiative.department_id)
        .join(creator, creator.id == Initiative.created_by)
        .where(
            sql_private_initiative_filter(viewer_group_ids),
            Initiative.private_embedding.is_not(None),
        )
    )
    if not include_archived:
        stmt = stmt.where(Initiative.status != "archived")
    if exclude_id is not None:
        stmt = stmt.where(Initiative.id != exclude_id)
    stmt = stmt.order_by(sim_expr.desc()).limit(limit)
    rows = (await session.execute(stmt)).all()
    return [
        (r[0], r[1], r[2], max(0.0, min(1.0, float(r[3]))))
        for r in rows
        if float(r[3]) >= min_score
    ]


async def list_visible_initiatives(
    session: AsyncSession,
    *,
    viewer_group_ids: Sequence[uuid.UUID],
    viewer_id: uuid.UUID | None = None,
    is_manager_or_admin: bool = False,
    status: str | None = None,
    department_id: uuid.UUID | None = None,
    visibility: str | None = None,
    text_query: str | None = None,
    limit: int = 100,
) -> list[tuple[Initiative, str, str, str | None]]:
    """Liste les initiatives autorisées ; le filtre texte `q` ne touche JAMAIS `private_tsv` sans ACL."""
    creator = aliased(User)
    validator = aliased(User)
    stmt = (
        select(Initiative, Department.name, creator.full_name, validator.full_name)
        .join(Department, Department.id == Initiative.department_id)
        .join(creator, creator.id == Initiative.created_by)
        .outerjoin(validator, validator.id == Initiative.validated_by)
        .where(sql_visible_initiative_filter(viewer_group_ids))
    )
    if not is_manager_or_admin:
        if viewer_id is not None:
            stmt = stmt.where(
                or_(
                    Initiative.status != "pending_validation",
                    Initiative.created_by == viewer_id,
                )
            )
        else:
            stmt = stmt.where(Initiative.status != "pending_validation")
    if status:
        stmt = stmt.where(Initiative.status == status)
    if department_id is not None:
        stmt = stmt.where(Initiative.department_id == department_id)
    if visibility:
        stmt = stmt.where(Initiative.visibility == visibility)
    if text_query and text_query.strip():
        q_clean = text_query.strip()
        like_pat = f"%{q_clean}%"
        tsq = func.plainto_tsquery("french", q_clean)
        public_match = and_(
            sql_public_initiative_filter(),
            or_(
                Initiative.public_tsv.op("@@")(tsq),
                Initiative.title.ilike(like_pat),
                Initiative.public_summary.ilike(like_pat),
            ),
        )
        if viewer_group_ids:
            private_match = and_(
                sql_private_initiative_filter(viewer_group_ids),
                or_(
                    Initiative.private_tsv.op("@@")(tsq),
                    Initiative.title.ilike(like_pat),
                    Initiative.public_summary.ilike(like_pat),
                    Initiative.full_description.ilike(like_pat),
                ),
            )
            stmt = stmt.where(or_(public_match, private_match))
        else:
            stmt = stmt.where(public_match)

    stmt = stmt.order_by(Initiative.created_at.desc()).limit(limit)
    rows = (await session.execute(stmt)).all()
    return [(r[0], r[1], r[2], r[3]) for r in rows]


async def fetch_initiative_row(
    session: AsyncSession, initiative_id: uuid.UUID
) -> tuple[Initiative, str, str, str | None] | None:
    creator = aliased(User)
    validator = aliased(User)
    stmt = (
        select(Initiative, Department.name, creator.full_name, validator.full_name)
        .join(Department, Department.id == Initiative.department_id)
        .join(creator, creator.id == Initiative.created_by)
        .outerjoin(validator, validator.id == Initiative.validated_by)
        .where(Initiative.id == initiative_id)
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1], row[2], row[3]) if row else None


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


async def fetch_existing_skill_ids(
    session: AsyncSession, skill_ids: Sequence[uuid.UUID]
) -> set[uuid.UUID]:
    if not skill_ids:
        return set()
    rows = (
        await session.scalars(select(Skill.id).where(Skill.id.in_(list(dict.fromkeys(skill_ids)))))
    ).all()
    return set(rows)


async def fetch_skills_by_initiatives(
    session: AsyncSession, initiative_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, list[str]]:
    if not initiative_ids:
        return {}
    rows = (
        await session.execute(
            select(InitiativeSkill.initiative_id, Skill.name)
            .join(Skill, Skill.id == InitiativeSkill.skill_id)
            .where(InitiativeSkill.initiative_id.in_(list(initiative_ids)))
            .order_by(Skill.name.asc())
        )
    ).all()
    out: dict[uuid.UUID, list[str]] = {}
    for iid, sname in rows:
        out.setdefault(iid, []).append(sname)
    return out


async def fetch_co_initiators_by_initiatives(
    session: AsyncSession, initiative_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, list[str]]:
    if not initiative_ids:
        return {}
    rows = (
        await session.execute(
            select(InitiativeMember.initiative_id, User.full_name)
            .join(User, User.id == InitiativeMember.user_id)
            .where(
                InitiativeMember.initiative_id.in_(list(initiative_ids)),
                InitiativeMember.role == "co_initiator",
            )
            .order_by(InitiativeMember.joined_at.asc())
        )
    ).all()
    out: dict[uuid.UUID, list[str]] = {}
    for iid, uname in rows:
        out.setdefault(iid, []).append(uname)
    return out


async def fetch_initiative_members(
    session: AsyncSession, initiative_id: uuid.UUID
) -> list[tuple[InitiativeMember, User, str]]:
    stmt = (
        select(InitiativeMember, User, Department.name)
        .join(User, User.id == InitiativeMember.user_id)
        .join(Department, Department.id == User.department_id)
        .where(InitiativeMember.initiative_id == initiative_id)
        .order_by(InitiativeMember.joined_at.asc())
    )
    return [(r[0], r[1], r[2]) for r in (await session.execute(stmt)).all()]


async def fetch_visible_initiative_links(
    session: AsyncSession,
    initiative_id: uuid.UUID,
    viewer_group_ids: Sequence[uuid.UUID],
) -> list[tuple[InitiativeLink, str, str]]:
    """Ne retourne que les liens dont les deux extrémités sont visibles par le lecteur."""
    src = aliased(Initiative)
    tgt = aliased(Initiative)
    stmt = (
        select(
            InitiativeLink,
            src.title,
            tgt.title,
            src.visibility,
            src.allowed_group_ids,
            tgt.visibility,
            tgt.allowed_group_ids,
        )
        .join(src, src.id == InitiativeLink.source_initiative_id)
        .join(tgt, tgt.id == InitiativeLink.target_initiative_id)
        .where(
            or_(
                InitiativeLink.source_initiative_id == initiative_id,
                InitiativeLink.target_initiative_id == initiative_id,
            )
        )
        .order_by(InitiativeLink.created_at.desc())
    )
    viewer_set = set(viewer_group_ids)
    results: list[tuple[InitiativeLink, str, str]] = []
    for lnk, stitle, ttitle, svis, sgids, tvis, tgids in (await session.execute(stmt)).all():
        src_ok = svis != "restricted" or bool(viewer_set & set(sgids))
        tgt_ok = tvis != "restricted" or bool(viewer_set & set(tgids))
        if src_ok and tgt_ok:
            results.append((lnk, stitle, ttitle))
    return results


async def replace_initiative_skills(
    session: AsyncSession, initiative_id: uuid.UUID, skill_ids: Sequence[uuid.UUID]
) -> None:
    await session.execute(
        delete(InitiativeSkill).where(InitiativeSkill.initiative_id == initiative_id)
    )
    for sid in dict.fromkeys(skill_ids):
        session.add(InitiativeSkill(initiative_id=initiative_id, skill_id=sid))


async def fetch_volunteer_reviewers(
    session: AsyncSession,
    *,
    excluded_user_ids: Sequence[uuid.UUID],
    excluded_department_id: uuid.UUID | None,
) -> list[tuple[User, str, str | None, list[str]]]:
    """Sélectionne les profils volontaires « Esprit critique » hors équipe projet."""
    stmt = (
        select(User, Department.name, JobDescription.title)
        .join(Department, Department.id == User.department_id)
        .outerjoin(JobDescription, JobDescription.id == User.job_description_id)
        .where(
            User.is_active.is_(True),
            User.is_volunteer_reviewer.is_(True),
        )
    )
    if excluded_user_ids:
        stmt = stmt.where(User.id.notin_(list(excluded_user_ids)))
    if excluded_department_id is not None:
        stmt = stmt.where(User.department_id != excluded_department_id)
    rows = (await session.execute(stmt)).all()
    if not rows:
        return []

    uids = [r[0].id for r in rows]
    sk_rows = (
        await session.execute(
            select(UserSkill.user_id, Skill.name)
            .join(Skill, Skill.id == UserSkill.skill_id)
            .where(
                UserSkill.user_id.in_(uids),
                UserSkill.is_validated_by_user.is_(True),
                UserSkill.is_hidden_by_user.is_(False),
            )
        )
    ).all()
    sk_map: dict[uuid.UUID, list[str]] = {}
    for uid, sname in sk_rows:
        sk_map.setdefault(uid, []).append(sname)
    return [(r[0], r[1], r[2], sorted(sk_map.get(r[0].id, []))) for r in rows]
