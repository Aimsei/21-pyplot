"""Requêtes SQL du domaine auth_acl (résolution identité et groupes d'habilitation)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth_acl.models import SecurityGroup, UserGroup
from app.modules.identity_org.models import Department, JobDescription, User


async def fetch_user_with_context(
    session: AsyncSession,
    *,
    user_id: uuid.UUID | None = None,
    email: str | None = None,
    sso_subject: str | None = None,
) -> tuple[User, str, str | None, list[SecurityGroup]] | None:
    """Charge un utilisateur actif avec son département, son poste et ses groupes."""
    stmt = (
        select(User, Department.name, JobDescription.title)
        .join(Department, User.department_id == Department.id)
        .outerjoin(JobDescription, User.job_description_id == JobDescription.id)
        .where(User.is_active.is_(True))
    )
    if user_id is not None:
        stmt = stmt.where(User.id == user_id)
    elif email is not None:
        stmt = stmt.where(User.email == email)
    elif sso_subject is not None:
        stmt = stmt.where(User.sso_subject == sso_subject)
    else:
        return None

    row = (await session.execute(stmt)).first()
    if row is None:
        return None

    user, dept_name, job_title = row[0], row[1], row[2]
    groups_stmt = (
        select(SecurityGroup)
        .join(UserGroup, UserGroup.group_id == SecurityGroup.id)
        .where(UserGroup.user_id == user.id)
        .order_by(SecurityGroup.code.asc())
    )
    groups = list((await session.scalars(groups_stmt)).all())
    return user, dept_name, job_title, groups


async def list_all_active_users_with_groups(
    session: AsyncSession,
) -> list[tuple[User, str, str | None, list[str]]]:
    """Liste tous les utilisateurs actifs et leurs codes de groupe (sélecteur dev local)."""
    stmt = (
        select(User, Department.name, JobDescription.title)
        .join(Department, User.department_id == Department.id)
        .outerjoin(JobDescription, User.job_description_id == JobDescription.id)
        .where(User.is_active.is_(True))
        .order_by(User.hierarchy_level.desc(), User.full_name.asc())
    )
    rows = (await session.execute(stmt)).all()
    if not rows:
        return []

    ug_stmt = select(UserGroup.user_id, SecurityGroup.code).join(
        SecurityGroup, SecurityGroup.id == UserGroup.group_id
    )
    groups_by_user: dict[uuid.UUID, list[str]] = {}
    for uid, code in (await session.execute(ug_stmt)).all():
        groups_by_user.setdefault(uid, []).append(code)

    return [(r[0], r[1], r[2], sorted(groups_by_user.get(r[0].id, []))) for r in rows]


async def fetch_security_groups_by_codes(
    session: AsyncSession, codes: list[str]
) -> list[SecurityGroup]:
    if not codes:
        return []
    stmt = select(SecurityGroup).where(SecurityGroup.code.in_(codes))
    return list((await session.scalars(stmt)).all())


async def auto_provision_sso_user(
    session: AsyncSession,
    *,
    sso_subject: str,
    email: str,
    full_name: str,
    role: str,
    hierarchy_level: int,
    default_weekly_quota: int,
) -> User | None:
    """Crée automatiquement un compte SSO si un département par défaut existe en base."""
    dept = await session.scalar(select(Department).order_by(Department.code.asc()).limit(1))
    if dept is None:
        return None
    user = User(
        sso_subject=sso_subject,
        email=email,
        full_name=full_name,
        role=role,
        hierarchy_level=hierarchy_level,
        department_id=dept.id,
        weekly_quota_max=default_weekly_quota,
        availability_status="open",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    default_grp = await session.scalar(select(SecurityGroup).where(SecurityGroup.code == "GRP_ALL"))
    if default_grp is not None:
        session.add(UserGroup(user_id=user.id, group_id=default_grp.id))
    await session.commit()
    return user
