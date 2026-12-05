"""Requêtes SQL du domaine identity_org (données de référence)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity_org.models import Department, SecurityGroup


async def list_departments(session: AsyncSession) -> list[Department]:
    return list(
        (await session.execute(select(Department).order_by(Department.name))).scalars().all()
    )


async def list_security_groups(session: AsyncSession) -> list[SecurityGroup]:
    return list(
        (await session.execute(select(SecurityGroup).order_by(SecurityGroup.code))).scalars().all()
    )
