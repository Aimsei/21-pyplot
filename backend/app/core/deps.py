"""Dépendances FastAPI injectables dans les routes.

`get_db` fournit la session ; `get_runtime` / `get_build` fournissent les configs
validées au démarrage ; `get_current_user` résout l'utilisateur authentifié.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig
from app.core.session import get_db_session
from app.core.settings import EnvSettings


def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    return cast("async_sessionmaker[AsyncSession]", request.app.state.session_factory)


async def get_db(
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> AsyncIterator[AsyncSession]:
    async for session in get_db_session(factory):
        yield session


def get_env(request: Request) -> EnvSettings:
    return cast(EnvSettings, request.app.state.env_settings)


def get_runtime(request: Request) -> RuntimeConfig:
    return cast(RuntimeConfig, request.app.state.runtime_config)


def get_build(request: Request) -> BuildConfig:
    return cast(BuildConfig, request.app.state.build_config)


# Alias pratiques pour les routes
DbSession = Annotated[AsyncSession, Depends(get_db)]
RuntimeDep = Annotated[RuntimeConfig, Depends(get_runtime)]
BuildDep = Annotated[BuildConfig, Depends(get_build)]
EnvDep = Annotated[EnvSettings, Depends(get_env)]
