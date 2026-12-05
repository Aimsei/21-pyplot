"""Routes d'authentification (dev users, whoami)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps_auth import CurrentUser
from app.core.deps import DbSession, RuntimeDep
from app.modules.auth_acl.schemas import AuthenticatedUser, DevUserOption
from app.modules.auth_acl.services import list_dev_users

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=AuthenticatedUser)
async def me(user: CurrentUser) -> AuthenticatedUser:
    return user


@router.get("/dev-users", response_model=list[DevUserOption])
async def dev_users(db: DbSession, rcfg: RuntimeDep) -> list[DevUserOption]:
    return await list_dev_users(db, rcfg)
