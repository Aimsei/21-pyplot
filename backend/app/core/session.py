"""Moteur PostgreSQL async + factory de sessions avec pool de connexions optimisé.

Pattern : engine singleton + `async_sessionmaker` avec `expire_on_commit=False`
pour garder les objets utilisables après commit (évite les DetachedInstanceError).
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.settings import EnvSettings


def create_engine_and_sessionmaker(
    database_url: str,
    *,
    pool_size: int = 10,
    max_overflow: int = 20,
    pool_recycle: int = 3600,
    pool_timeout: int = 30,
) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    """Crée le moteur async avec pool de connexions et la factory de sessions."""
    engine = create_async_engine(
        database_url,
        echo=False,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_recycle=pool_recycle,
        pool_timeout=pool_timeout,
        pool_pre_ping=True,  # Vérifie la connexion avant usage (évite les connexions mortes)
    )
    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    return engine, session_factory


async def get_db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Dependency FastAPI — fournit une session par requête avec commit/rollback auto."""
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def build_engine_from_env(env: EnvSettings) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    """Construit engine + factory à partir des settings d'environnement."""
    return create_engine_and_sessionmaker(
        env.database_url,
        pool_size=env.db_pool_size,
        max_overflow=env.db_max_overflow,
        pool_recycle=env.db_pool_recycle,
        pool_timeout=env.db_pool_timeout,
    )
