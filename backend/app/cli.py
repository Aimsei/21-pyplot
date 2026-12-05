"""Interface en ligne de commande d'exploitation (seed, purge RGPD, maintenance, audit config)."""

from __future__ import annotations

import argparse
import asyncio
import json

from app.core.config_build import load_build_config
from app.core.config_runtime import load_runtime_config
from app.core.logging import configure_logging
from app.core.settings import EnvSettings
from app.db.seed import seed_database
from app.db.session import create_engine_and_sessionmaker
from app.modules.compliance_jobs.services import run_gdpr_purge, run_maintenance_jobs
from app.modules.embeddings_client.services import (
    EmbeddingsPort,
    HttpEmbeddingsClient,
    LocalHashEmbeddingsClient,
)


async def _run_seed(*, use_local_hash: bool) -> None:
    env = EnvSettings()
    configure_logging(env.log_level)
    bcfg = load_build_config(env.build_config_path)
    rcfg = load_runtime_config(env.runtime_config_path)
    engine, factory = create_engine_and_sessionmaker(env.database_url)
    emb: EmbeddingsPort = (
        LocalHashEmbeddingsClient(expected_dimension=bcfg.embedding.dimension)
        if use_local_hash
        else HttpEmbeddingsClient(
            base_url=env.embeddings_service_url,
            expected_dimension=bcfg.embedding.dimension,
            timeout_seconds=max(env.embeddings_timeout_seconds, 60.0),
        )
    )
    try:
        async with factory() as session:
            summary = await seed_database(session, emb, bcfg, rcfg)
            print(json.dumps({"status": "ok", "seeded": summary}, indent=2))
    finally:
        await engine.dispose()


async def _run_purge() -> None:
    env = EnvSettings()
    configure_logging(env.log_level)
    rcfg = load_runtime_config(env.runtime_config_path)
    engine, factory = create_engine_and_sessionmaker(env.database_url)
    try:
        async with factory() as session:
            report = await run_gdpr_purge(session, rcfg)
            print(report.model_dump_json(indent=2))
    finally:
        await engine.dispose()


async def _run_maintenance() -> None:
    env = EnvSettings()
    configure_logging(env.log_level)
    engine, factory = create_engine_and_sessionmaker(env.database_url)
    try:
        async with factory() as session:
            report = await run_maintenance_jobs(session)
            print(report.model_dump_json(indent=2))
    finally:
        await engine.dispose()


def _run_validate_config() -> None:
    env = EnvSettings()
    bcfg = load_build_config(env.build_config_path)
    rcfg = load_runtime_config(env.runtime_config_path)
    print(
        json.dumps(
            {
                "status": "valid",
                "build": {
                    "app": f"{bcfg.app.name}@{bcfg.app.version}",
                    "provider": bcfg.embedding.provider,
                    "model": bcfg.embedding.model_name,
                    "dimension": bcfg.embedding.dimension,
                },
                "runtime": {
                    "organization": rcfg.organization.name,
                    "auth_mode": rcfg.auth.mode,
                    "manager_validation_required": rcfg.initiatives.manager_validation_required,
                    "rgpd_ttl_days": rcfg.compliance.solicitation_nominative_ttl_days,
                    "hash": rcfg.content_hash(),
                },
            },
            indent=2,
            ensure_ascii=False,
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="CLI d'exploitation backend.")
    sub = parser.add_subparsers(dest="command", required=True)

    seed_cmd = sub.add_parser("seed", help="Peuple la base avec les données de démo (idempotent).")
    seed_cmd.add_argument(
        "--local-hash",
        action="store_true",
        help="Utilise le vectoriseur hash_local en mémoire sans appeler le conteneur embeddings.",
    )
    sub.add_parser(
        "purge-gdpr",
        help="Purge les identifiants nominatifs dans `solicitations` au-delà du TTL runtime.",
    )
    sub.add_parser(
        "run-maintenance",
        help="Lève les modes Focus expirés, marque les questions échues et agrège les flux Phase 3.",
    )
    sub.add_parser("validate-config", help="Valide build.yaml et runtime.yaml.")

    args = parser.parse_args()
    if args.command == "seed":
        asyncio.run(_run_seed(use_local_hash=args.local_hash))
    elif args.command == "purge-gdpr":
        asyncio.run(_run_purge())
    elif args.command == "run-maintenance":
        asyncio.run(_run_maintenance())
    elif args.command == "validate-config":
        _run_validate_config()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
