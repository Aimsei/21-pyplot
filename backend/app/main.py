"""Point d'entrée FastAPI — validation fail-fast des configs, lifespan, scheduler conformité."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config_build import BuildConfig, load_build_config
from app.core.config_runtime import RuntimeConfig, load_runtime_config
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.session import build_engine_from_env
from app.core.settings import EnvSettings
from app.modules.compliance_jobs.services import run_gdpr_purge, run_maintenance_jobs
from app.modules.embeddings_client.services import EmbeddingsPort, HttpEmbeddingsClient

logger = logging.getLogger(__name__)


def create_app(
    *,
    env_settings: EnvSettings | None = None,
    build_config: BuildConfig | None = None,
    runtime_config: RuntimeConfig | None = None,
    embeddings_client: EmbeddingsPort | None = None,
    enable_scheduler: bool = True,
) -> FastAPI:
    """Construit l'app FastAPI avec configs validées et dépendances injectables."""
    env = env_settings or EnvSettings()
    configure_logging(env.log_level)

    # Validation fail-fast AVANT l'ouverture des routes
    bcfg = build_config or load_build_config(env.build_config_path)
    rcfg = runtime_config or load_runtime_config(env.runtime_config_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine, session_factory = build_engine_from_env(env)
        emb: EmbeddingsPort = embeddings_client or HttpEmbeddingsClient(
            base_url=env.embeddings_service_url,
            expected_dimension=bcfg.embedding.dimension,
            timeout_seconds=env.embeddings_timeout_seconds,
        )
        app.state.env_settings = env
        app.state.build_config = bcfg
        app.state.runtime_config = rcfg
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

        scheduler: AsyncIOScheduler | None = None
        if enable_scheduler and rcfg.compliance.enable_background_scheduler:
            scheduler = AsyncIOScheduler()

            async def _compliance_job() -> None:
                async with session_factory() as session:
                    await run_gdpr_purge(session, rcfg)
                    await run_maintenance_jobs(session)

            scheduler.add_job(_compliance_job, "interval", hours=24, id="compliance_daily")
            scheduler.start()

        try:
            yield
        finally:
            if scheduler is not None:
                scheduler.shutdown()
            await engine.dispose()

    app = FastAPI(
        title=bcfg.branding.default_app_title,
        version=bcfg.app.version,
        description="Plateforme souveraine de mise en relation d'experts (air-gapped, sans LLM).",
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
