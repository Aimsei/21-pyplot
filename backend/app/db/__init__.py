"""
app.db — Connexion PostgreSQL async, gestion des sessions et transactions.
"""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_database_url() -> str:
    """Construit l'URL de connexion depuis les variables d'environnement."""
    host = os.environ.get("DB_HOST", "db")
    port = os.environ.get("DB_PORT", "5432")
    name = os.environ.get("DB_NAME", "expert_finder")
    user = os.environ.get("DB_USER", "expert_finder")
    password = os.environ.get("DB_PASSWORD", "")
    return f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{name}"


def get_engine() -> AsyncEngine:
    """Singleton du moteur async SQLAlchemy."""
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            get_database_url(),
            echo=False,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency FastAPI — fournit une session par requête."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Initialise la connexion et crée le schéma (tables + extensions)."""
    from sqlalchemy import text

    from app.db.models import Base

    engine = get_engine()
    async with engine.begin() as conn:
        # Extensions pgvector + pg_trgm
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        # Création de toutes les tables si elles n'existent pas
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Ferme proprement la connexion (à appeler à l'arrêt)."""
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
