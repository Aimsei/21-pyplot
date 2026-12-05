"""Requêtes SQL du domaine auth_acl (résolution utilisateur, groupes, contexte)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.identity_org.models import (
    Department,
    JobProfile,
    SecurityGroup,
    User,
    UserSecurityGroup,
)


async def fetch_user_with_context(
    session: AsyncSession,
    *,
    user_id: uuid.UUID | None = None,
    email: str | None = None,
    sso_subject: str | None = None,
) -> tuple[User, str | None, str | None, list[SecurityGroup]] | None:
    """Charge un utilisateur avec son département, fiche de poste et groupes ACL."""
    stmt = (
        select(User)
        .options(
            selectinload(User.department),
            selectinload(User.group_memberships).selectinload(
                UserSecurityGroup.group_id.cast(SecurityGroup)
            ),
        )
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

    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None:
        return None

    dept_name = user.department.name if user.department else None
    job_title = None
    if user.job_profile_id is not None:
        jp_result = await session.execute(
            select(JobProfile.title).where(JobProfile.id == user.job_profile_id)
        )
        job_title = jp_result.scalar_one_or_none()

    # Groupes via la table de liaison
    groups_result = await session.execute(
        select(SecurityGroup)
        .join(UserSecurityGroup, UserSecurityGroup.group_id == SecurityGroup.id)
        .where(UserSecurityGroup.user_id == user.id)
    )
    groups = list(groups_result.scalars().all())

    return user, dept_name, job_title, groups


async def fetch_security_groups_by_codes(
    session: AsyncSession, codes: list[str]
) -> list[SecurityGroup]:
    """Récupère les groupes de sécurité par leurs codes (ex: depuis les claims OIDC)."""
    if not codes:
        return []
    result = await session.execute(select(SecurityGroup).where(SecurityGroup.code.in_(codes)))
    return list(result.scalars().all())


async def list_all_active_users_with_groups(
    session: AsyncSession,
) -> list[tuple[User, str | None, str | None, list[str]]]:
    """Liste tous les utilisateurs actifs avec département, poste et codes de groupes (mode dev)."""
    result = await session.execute(
        select(User, Department.name)
        .outerjoin(Department, User.department_id == Department.id)
        .where(User.is_active.is_(True))
        .order_by(User.full_name)
    )
    rows: list[tuple[User, str | None, str | None, list[str]]] = []
    for user, dept_name in result.all():
        job_title = None
        if user.job_profile_id is not None:
            jp = await session.execute(
                select(JobProfile.title).where(JobProfile.id == user.job_profile_id)
            )
            job_title = jp.scalar_one_or_none()
        groups = await session.execute(
            select(SecurityGroup.code)
            .join(UserSecurityGroup, UserSecurityGroup.group_id == SecurityGroup.id)
            .where(UserSecurityGroup.user_id == user.id)
        )
        gcodes = sorted(groups.scalars().all())
        rows.append((user, dept_name, job_title, gcodes))
    return rows
