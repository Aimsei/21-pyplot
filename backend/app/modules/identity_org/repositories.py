"""Requêtes SQL du domaine identity_org."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth_acl.models import SecurityGroup, UserGroup
from app.modules.auth_acl.services import sql_visible_initiative_filter
from app.modules.identity_org.models import Department, JobDescription, User
from app.modules.initiatives.models import Initiative, InitiativeMember
from app.modules.questions_rerouting.models import Question
from app.modules.skills_profile.models import Skill, UserSkill


async def list_departments(session: AsyncSession) -> list[Department]:
    stmt = select(Department).order_by(Department.name.asc())
    return list((await session.scalars(stmt)).all())


async def list_security_groups(session: AsyncSession) -> list[SecurityGroup]:
    stmt = select(SecurityGroup).order_by(SecurityGroup.code.asc())
    return list((await session.scalars(stmt)).all())


async def list_job_descriptions(
    session: AsyncSession, department_id: uuid.UUID | None = None
) -> list[tuple[JobDescription, str]]:
    stmt = select(JobDescription, Department.name).join(
        Department, Department.id == JobDescription.department_id
    )
    if department_id is not None:
        stmt = stmt.where(JobDescription.department_id == department_id)
    stmt = stmt.order_by(Department.name.asc(), JobDescription.title.asc())
    return [(r[0], r[1]) for r in (await session.execute(stmt)).all()]


async def list_directory(
    session: AsyncSession, *, include_groups: bool = False
) -> list[tuple[User, str, str | None, list[str]]]:
    stmt = (
        select(User, Department.name, JobDescription.title)
        .join(Department, Department.id == User.department_id)
        .outerjoin(JobDescription, JobDescription.id == User.job_description_id)
        .where(User.is_active.is_(True))
        .order_by(User.full_name.asc())
    )
    rows = (await session.execute(stmt)).all()
    groups_map: dict[uuid.UUID, list[str]] = {}
    if include_groups and rows:
        ug_rows = (
            await session.execute(
                select(UserGroup.user_id, SecurityGroup.code).join(
                    SecurityGroup, SecurityGroup.id == UserGroup.group_id
                )
            )
        ).all()
        for uid, code in ug_rows:
            groups_map.setdefault(uid, []).append(code)
    return [(r[0], r[1], r[2], sorted(groups_map.get(r[0].id, []))) for r in rows]


async def replace_user_groups(
    session: AsyncSession, user_id: uuid.UUID, group_ids: Sequence[uuid.UUID]
) -> None:
    await session.execute(delete(UserGroup).where(UserGroup.user_id == user_id))
    for gid in dict.fromkeys(group_ids):
        session.add(UserGroup(user_id=user_id, group_id=gid))


async def get_visible_initiatives_for_user(
    session: AsyncSession,
    target_user_id: uuid.UUID,
    viewer_group_ids: Sequence[uuid.UUID],
) -> list[tuple[Initiative, str]]:
    """Liste les projets où `target_user_id` intervient, sous pre-filter ACL du lecteur."""
    stmt = (
        select(Initiative, InitiativeMember.role)
        .join(InitiativeMember, InitiativeMember.initiative_id == Initiative.id)
        .where(
            InitiativeMember.user_id == target_user_id,
            Initiative.status != "archived",
            sql_visible_initiative_filter(viewer_group_ids),
        )
        .order_by(Initiative.updated_at.desc())
    )
    return [(r[0], r[1]) for r in (await session.execute(stmt)).all()]


async def get_referent_questions_for_user(
    session: AsyncSession, target_user_id: uuid.UUID, limit: int = 20
) -> list[Question]:
    stmt = (
        select(Question)
        .where(Question.final_referent_id == target_user_id)
        .order_by(Question.usefulness_score.desc(), Question.created_at.desc())
        .limit(limit)
    )
    return list((await session.scalars(stmt)).all())


async def get_candidate_successor_skills(
    session: AsyncSession,
    *,
    excluded_user_id: uuid.UUID,
    target_skill_ids: Sequence[uuid.UUID],
) -> list[tuple[User, str, str | None, str]]:
    """Retourne les paires (candidat, dept, poste, nom_compétence) partageant les compétences."""
    if not target_skill_ids:
        return []
    stmt = (
        select(User, Department.name, JobDescription.title, Skill.name)
        .join(UserSkill, UserSkill.user_id == User.id)
        .join(Skill, Skill.id == UserSkill.skill_id)
        .join(Department, Department.id == User.department_id)
        .outerjoin(JobDescription, JobDescription.id == User.job_description_id)
        .where(
            User.is_active.is_(True),
            User.id != excluded_user_id,
            User.departure_date.is_(None),
            UserSkill.skill_id.in_(list(target_skill_ids)),
            UserSkill.is_validated_by_user.is_(True),
            UserSkill.is_hidden_by_user.is_(False),
        )
    )
    return [(r[0], r[1], r[2], r[3]) for r in (await session.execute(stmt)).all()]
