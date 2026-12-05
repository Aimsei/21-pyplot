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
from app.core.session import build_engine_from_env
from app.core.settings import EnvSettings
from app.modules.compliance_jobs.services import run_all_compliance_jobs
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
    logging.basicConfig(level=getattr(logging, env.log_level.upper(), logging.INFO))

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
            "Backend démarré — build=%s runtime_hash=%s auth=%s",
            bcfg.app.version,
            rcfg.content_hash()[:12],
            rcfg.auth.mode,
        )

        scheduler: AsyncIOScheduler | None = None
        if enable_scheduler and rcfg.compliance.enable_background_scheduler:
            scheduler = AsyncIOScheduler()
            scheduler.add_job(
                run_all_compliance_jobs,
                "interval",
                hours=24,
                args=[],
                id="compliance_daily",
                kwargs={"rcfg": rcfg},
            )

            # APScheduler ne peut pas passer de session async directement : wrapper
            async def _job() -> None:
                async with session_factory() as session:
                    await run_all_compliance_jobs(session, rcfg)

            scheduler.remove_all_jobs()
            scheduler.add_job(_job, "interval", hours=24, id="compliance_daily")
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
