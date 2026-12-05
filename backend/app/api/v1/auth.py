"""Routes d'authentification (`/auth/me`, sélecteur dev local conditionnel)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.core.deps import get_current_user, get_db_session, get_env_settings, get_runtime_config
from app.core.errors import ForbiddenError
from app.core.settings import EnvSettings
from app.modules.auth_acl import services as auth_services
from app.modules.auth_acl.schemas import AuthenticatedUser, DevSwitchIn, DevUserOption

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=AuthenticatedUser)
async def get_me(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    return current_user


@router.get("/dev-users", response_model=list[DevUserOption])
async def list_dev_users(
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
) -> list[DevUserOption]:
    return await auth_services.list_dev_users(session, runtime_cfg)


@router.post("/dev-switch", response_model=AuthenticatedUser)
async def switch_dev_user(
    payload: DevSwitchIn,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    env: EnvSettings = Depends(get_env_settings),
) -> AuthenticatedUser:
    if runtime_cfg.auth.mode != "dev_local":
        raise ForbiddenError("Le changement d'utilisateur dev est désactivé en mode OIDC.")
    user = await auth_services.resolve_current_user(
        session,
        runtime_cfg,
        env,
        authorization_header=None,
        dev_user_id_header=str(payload.user_id),
        dev_user_email_header=None,
        dev_user_cookie=None,
    )
    response.set_cookie(
        key="dev_user_id",
        value=str(user.id),
        httponly=False,
        samesite="lax",
        path="/",
    )
    return user
