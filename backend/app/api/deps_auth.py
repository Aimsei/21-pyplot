"""Dépendance d'authentification FastAPI — résout l'utilisateur courant."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header

from app.core.deps import DbSession, EnvDep, RuntimeDep
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import resolve_current_user


async def get_current_user(
    db: DbSession,
    rcfg: RuntimeDep,
    env: EnvDep,
    authorization: Annotated[str | None, Header()] = None,
    x_dev_user_id: Annotated[str | None, Header()] = None,
    x_dev_user_email: Annotated[str | None, Header()] = None,
) -> AuthenticatedUser:
    return await resolve_current_user(
        db,
        rcfg,
        env,
        authorization_header=authorization,
        dev_user_id_header=x_dev_user_id,
        dev_user_email_header=x_dev_user_email,
    )


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
