"""Dépendances FastAPI partagées (plomberie uniquement, zéro logique métier)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, cast

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig
from app.core.settings import EnvSettings
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import require_roles, resolve_current_user
from app.modules.embeddings_client.services import EmbeddingsPort


def get_env_settings(request: Request) -> EnvSettings:
    return cast(EnvSettings, request.app.state.env_settings)


def get_build_config(request: Request) -> BuildConfig:
    return cast(BuildConfig, request.app.state.build_config)


def get_runtime_config(request: Request) -> RuntimeConfig:
    return cast(RuntimeConfig, request.app.state.runtime_config)


def get_embeddings_client(request: Request) -> EmbeddingsPort:
    return cast(EmbeddingsPort, request.app.state.embeddings_client)


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    factory = cast(async_sessionmaker[AsyncSession], request.app.state.session_factory)
    async with factory() as session:
        yield session


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    runtime_config: RuntimeConfig = Depends(get_runtime_config),
    env: EnvSettings = Depends(get_env_settings),
    authorization: str | None = Header(default=None),
    x_dev_user_id: str | None = Header(default=None),
    x_dev_user_email: str | None = Header(default=None),
    dev_user_id: str | None = Cookie(default=None),
) -> AuthenticatedUser:
    cached_jwks = cast(
        list[dict[str, Any]] | None,
        getattr(request.app.state, "oidc_jwks_keys", None),
    )
    return await resolve_current_user(
        session,
        runtime_config,
        env,
        authorization_header=authorization,
        dev_user_id_header=x_dev_user_id,
        dev_user_email_header=x_dev_user_email,
        dev_user_cookie=dev_user_id,
        cached_jwks=cached_jwks,
    )


async def require_manager_or_admin(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    require_roles(current_user, ("manager", "director", "admin"))
    return current_user


async def require_admin(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    require_roles(current_user, ("admin",))
    return current_user
