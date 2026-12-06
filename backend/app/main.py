"""Point d'entrée FastAPI — validation stricte fail-fast de `build.yaml` et `runtime.yaml`."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config_build import BuildConfig, load_build_config
from app.core.config_runtime import RuntimeConfig, load_runtime_config
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.settings import EnvSettings
from app.db.session import create_engine_and_sessionmaker
from app.modules.auth_acl.services import parse_oidc_jwks
from app.modules.compliance_jobs.services import run_gdpr_purge, run_maintenance_jobs
from app.modules.embeddings_client.services import EmbeddingsPort, HttpEmbeddingsClient

logger = logging.getLogger(__name__)


async def _compliance_scheduler_loop(app: FastAPI, interval_seconds: int = 3600) -> None:
    """Boucle asynchrone périodique (purge RGPD 30j + expirations Focus/questions)."""
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            async with app.state.session_factory() as session:
                await run_gdpr_purge(session, app.state.runtime_config)
                await run_maintenance_jobs(session)
        except Exception as exc:
            logger.warning(
                "Erreur lors de l'exécution planifiée des tâches de conformité",
                extra={"structured": {"error_type": type(exc).__name__}},
            )


def create_app(
    *,
    env_settings: EnvSettings | None = None,
    build_config: BuildConfig | None = None,
    runtime_config: RuntimeConfig | None = None,
    embeddings_client: EmbeddingsPort | None = None,
    enable_scheduler: bool = True,
) -> FastAPI:
    """Construit l'instance FastAPI avec validation stricte des deux configurations."""
    env = env_settings or EnvSettings()
    configure_logging(env.log_level)

    # Validation fail-fast AVANT l'ouverture des routes
    bcfg = build_config or load_build_config(env.build_config_path)
    rcfg = runtime_config or load_runtime_config(env.runtime_config_path)

    if bcfg.app.environment_profile in ("prod", "airgapped") and rcfg.auth.mode == "dev_local":
        raise RuntimeError(
            "Configuration bloquée : auth.mode='dev_local' est interdit pour le profil "
            f"environment_profile='{bcfg.app.environment_profile}'. Utilisez auth.mode='oidc'."
        )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        cached_jwks = None
        if rcfg.auth.mode == "oidc" and env.oidc_jwks_json:
            try:
                cached_jwks = parse_oidc_jwks(env.oidc_jwks_json)
            except Exception as exc:
                raise RuntimeError("OIDC_JWKS_JSON invalide au démarrage.") from exc

        engine, session_factory = create_engine_and_sessionmaker(env.database_url)
        emb: EmbeddingsPort = embeddings_client or HttpEmbeddingsClient(
            base_url=env.embeddings_service_url,
            expected_dimension=bcfg.embedding.dimension,
            timeout_seconds=env.embeddings_timeout_seconds,
        )
        app.state.env_settings = env
        app.state.build_config = bcfg
        app.state.runtime_config = rcfg
        app.state.oidc_jwks_keys = cached_jwks
        app.state.engine = engine
        app.state.session_factory = session_factory
        app.state.embeddings_client = emb

        logger.info(
            "Backend démarré avec configurations BUILD et RUNTIME validées",
            extra={
                "structured": {
                    "app_version": bcfg.app.version,
                    "embedding_provider": bcfg.embedding.provider,
                    "embedding_model": bcfg.embedding.model_name,
                    "embedding_dimension": bcfg.embedding.dimension,
                    "auth_mode": rcfg.auth.mode,
                    "manager_validation_required": rcfg.initiatives.manager_validation_required,
                    "rgpd_ttl_days": rcfg.compliance.solicitation_nominative_ttl_days,
                    "runtime_hash": rcfg.content_hash()[:12],
                }
            },
        )

        scheduler_task: asyncio.Task[None] | None = None
        if enable_scheduler and rcfg.compliance.enable_background_scheduler:
            scheduler_task = asyncio.create_task(_compliance_scheduler_loop(app))

        try:
            yield
        finally:
            if scheduler_task is not None:
                scheduler_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await scheduler_task
            await engine.dispose()

    app = FastAPI(
        title=bcfg.branding.default_app_title,
        version=bcfg.app.version,
        description="Plateforme interne souveraine d'architecture de relations (sans LLM).",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=env.parsed_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
