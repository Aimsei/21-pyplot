"""Requêtes SQL du domaine initiatives (avec pre-filtering ACL obligatoire)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.auth_acl.services import sql_visible_initiative_filter
from app.modules.identity_org.models import Department, User
from app.modules.initiatives.models import Initiative, InitiativeMember


async def list_visible_initiatives(
    session: AsyncSession,
    viewer_group_ids: list[uuid.UUID],
    *,
    status: str | None = None,
    limit: int = 100,
) -> list[tuple[Initiative, str | None, str | None]]:
    """Liste les initiatives visibles par le viewer (jamais de restricted non autorisé)."""
    stmt = (
        select(Initiative, Department.name, User.full_name)
        .outerjoin(Department, Initiative.department_id == Department.id)
        .outerjoin(User, Initiative.created_by == User.id)
        .where(sql_visible_initiative_filter(viewer_group_ids))
        .order_by(Initiative.updated_at.desc())
        .limit(limit)
    )
    if status is not None:
        stmt = stmt.where(Initiative.status == status)
    result = await session.execute(stmt)
    return [(i, dn, un) for i, dn, un in result.all()]


async def get_initiative_by_id(
    session: AsyncSession, initiative_id: uuid.UUID
) -> tuple[Initiative, str | None, str | None] | None:
    stmt = (
        select(Initiative, Department.name, User.full_name)
        .outerjoin(Department, Initiative.department_id == Department.id)
        .outerjoin(User, Initiative.created_by == User.id)
        .where(Initiative.id == initiative_id)
    )
    result = await session.execute(stmt)
    row = result.first()
    if row is None:
        return None
    return row[0], row[1], row[2]
