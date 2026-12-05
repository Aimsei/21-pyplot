"""
Point d'entrée de l'application FastAPI.

Démarre le serveur uniquement si la configuration runtime est valide.
Lève les tâches planifiées (compliance_jobs) en arrière-plan.
"""

from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

import uvicorn
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import (
    config_routes,
    dev_routes,
    initiative_routes,
    manager_routes,
    profile_routes,
    question_routes,
    search_routes,
)
from app.core.config import ConfigError, get_config, load_runtime_config
from app.core.errors import AppError
from app.core.logging import get_logger, setup_logging
from app.db import close_db, init_db
from app.modules.compliance_jobs.service import run_all_compliance_jobs

logger = get_logger(__name__)

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Cycle de vie : démarrage (config + DB + jobs) et arrêt propre."""
    setup_logging()
    try:
        load_runtime_config()
        get_config()
        logger.info("runtime_config_validated")
    except ConfigError as exc:
        logger.error("startup_aborted", reason=str(exc))
        raise

    await init_db()
    logger.info("database_connected")

    # Seed automatique des données de démo en environnement dev
    if os.environ.get("SEED_DEMO_DATA", "").lower() in ("true", "1", "yes"):
        from app.api.dev_routes import seed_demo_data
        from app.db import get_session_factory

        factory = get_session_factory()
        async with factory() as session:
            result = await seed_demo_data(session)
            logger.info("demo_data_seeded", **{k: v for k, v in result.items() if k != "user_ids"})

    # Tâches planifiées
    scheduler.add_job(
        run_all_compliance_jobs, "interval", hours=24, id="compliance_daily"
    )
    scheduler.start()
    logger.info("scheduler_started")

    yield

    scheduler.shutdown()
    await close_db()
    logger.info("shutdown_complete")


app = FastAPI(
    title="Expert Finder API",
    version="1.0.0",
    description="API asynchrone pour la plateforme de mise en relation experts",
    lifespan=lifespan,
)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict(),
    )


# Inclusion des routeurs
app.include_router(config_routes.router)
app.include_router(search_routes.router)
app.include_router(question_routes.router)
app.include_router(initiative_routes.router)
app.include_router(profile_routes.router)
app.include_router(manager_routes.router)
app.include_router(dev_routes.router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"app": "Expert Finder API", "version": "1.0.0", "docs": "/docs"}


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
