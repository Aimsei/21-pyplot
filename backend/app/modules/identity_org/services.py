"""Services du domaine identity_org (données de référence en lecture)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity_org import repositories
from app.modules.identity_org.schemas import DepartmentOut, ReferenceDataOut, SecurityGroupOut


async def get_reference_data(session: AsyncSession) -> ReferenceDataOut:
    depts = await repositories.list_departments(session)
    groups = await repositories.list_security_groups(session)
    return ReferenceDataOut(
        departments=[
            DepartmentOut(id=d.id, code=d.code, name=d.name, site_location=d.site_location)
            for d in depts
        ],
        groups=[SecurityGroupOut(id=g.id, code=g.code, name=g.name) for g in groups],
    )
