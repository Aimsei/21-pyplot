"""Routes des données de référence (départements, groupes ACL)."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import DbSession
from app.modules.identity_org.schemas import ReferenceDataOut
from app.modules.identity_org.services import get_reference_data

router = APIRouter(prefix="/references", tags=["references"])


@router.get("", response_model=ReferenceDataOut)
async def references(db: DbSession) -> ReferenceDataOut:
    return await get_reference_data(db)
