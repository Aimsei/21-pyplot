"""
app.db.migrations — Script d'initialisation du schéma PostgreSQL.

Crée les extensions requises (pgvector, pg_trgm) et applique les migrations Alembic.
"""

from __future__ import annotations

from sqlalchemy import text

from app.db import get_engine


async def create_extensions() -> None:
    """Active les extensions PostgreSQL nécessaires."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))


async def run_migrations() -> None:
    """Point d'entrée pour appliquer les migrations Alembic."""
    await create_extensions()
    # Les migrations Alembic sont exécutées via la CLI alembic
