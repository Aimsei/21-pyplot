"""CLI d'administration — seed, purge RGPD, maintenance.

Usage:
    uv run python -m app.cli seed
    uv run python -m app.cli purge-gdpr
    uv run python -m app.cli run-maintenance
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig, load_runtime_config
from app.core.session import build_engine_from_env
from app.core.settings import EnvSettings
from app.modules.compliance_jobs.services import run_gdpr_purge, run_maintenance_jobs


async def _run_with_session(coro: Callable[[AsyncSession, RuntimeConfig], Awaitable[Any]]) -> None:
    env = EnvSettings()
    rcfg = load_runtime_config(env.runtime_config_path)
    engine, factory = build_engine_from_env(env)
    async with factory() as session:
        result = await coro(session, rcfg)
        await session.commit()
        print(result)
    await engine.dispose()


async def _seed(session: AsyncSession, rcfg: RuntimeConfig) -> dict[str, int]:
    from app.db.seed import seed_database
    from app.modules.embeddings_client.services import LocalHashEmbeddingsClient

    emb = LocalHashEmbeddingsClient(expected_dimension=384)
    return await seed_database(session, emb, rcfg)


def main() -> None:
    parser = argparse.ArgumentParser(description="CLI d'administration Expert Finder")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="Injecte les données de démo")
    sub.add_parser("purge-gdpr", help="Purge RGPD des sollicitations > TTL")
    sub.add_parser("run-maintenance", help="Expirations questions/focus")
    args = parser.parse_args()

    if args.command == "seed":
        asyncio.run(_run_with_session(_seed))
    elif args.command == "purge-gdpr":
        asyncio.run(_run_with_session(lambda s, r: run_gdpr_purge(s, r)))
    elif args.command == "run-maintenance":
        asyncio.run(_run_with_session(lambda s, r: run_maintenance_jobs(s)))


if __name__ == "__main__":
    main()
