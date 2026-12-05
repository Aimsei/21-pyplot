"""Routes du domaine initiatives."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.deps_auth import CurrentUser
from app.core.deps import DbSession, RuntimeDep
from app.modules.initiatives.schemas import InitiativeCreateIn, InitiativeOut
from app.modules.initiatives.services import create_initiative, get_initiative, list_initiatives

router = APIRouter(prefix="/initiatives", tags=["initiatives"])


@router.get("", response_model=list[InitiativeOut])
async def list_all(
    db: DbSession, rcfg: RuntimeDep, user: CurrentUser, status: str | None = None
) -> list[InitiativeOut]:
    return await list_initiatives(db, rcfg, user, status=status)


@router.post("", response_model=InitiativeOut, status_code=201)
async def create(
    db: DbSession, rcfg: RuntimeDep, user: CurrentUser, payload: InitiativeCreateIn
) -> InitiativeOut:
    return await create_initiative(db, rcfg, user, payload)


@router.get("/{initiative_id}", response_model=InitiativeOut)
async def get_one(
    initiative_id: uuid.UUID, db: DbSession, rcfg: RuntimeDep, user: CurrentUser
) -> InitiativeOut:
    return await get_initiative(db, rcfg, user, initiative_id)
