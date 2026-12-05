"""Routes Admin & Conformité (`/admin` — config active sans secret, jobs RGPD)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig
from app.core.deps import (
    get_build_config,
    get_db_session,
    get_embeddings_client,
    get_runtime_config,
    require_admin,
    require_manager_or_admin,
)
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.compliance_jobs import services as compliance_services
from app.modules.compliance_jobs.schemas import (
    DiagnosticsOut,
    MaintenanceReportOut,
    PurgeReportOut,
)
from app.modules.embeddings_client.services import EmbeddingsPort

router = APIRouter(prefix="/admin", tags=["admin"])


class ActiveConfigOut(BaseModel):
    runtime_config_hash: str
    build: dict[str, Any]
    runtime: dict[str, Any]


@router.get("/config", response_model=ActiveConfigOut)
async def get_active_config(
    build_cfg: BuildConfig = Depends(get_build_config),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    _manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> ActiveConfigOut:
    """Expose en lecture seule les configurations `build.yaml` et `runtime.yaml` (sans secrets)."""
    return ActiveConfigOut(
        runtime_config_hash=runtime_cfg.content_hash(),
        build=build_cfg.model_dump(mode="json"),
        runtime=runtime_cfg.model_dump(mode="json"),
    )


@router.get("/diagnostics", response_model=DiagnosticsOut)
async def get_diagnostics(
    session: AsyncSession = Depends(get_db_session),
    embeddings: EmbeddingsPort = Depends(get_embeddings_client),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    _manager: AuthenticatedUser = Depends(require_manager_or_admin),
) -> DiagnosticsOut:
    return await compliance_services.get_system_diagnostics(session, embeddings, runtime_cfg)


@router.post("/jobs/purge-gdpr", response_model=PurgeReportOut)
async def trigger_gdpr_purge(
    session: AsyncSession = Depends(get_db_session),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
    _admin: AuthenticatedUser = Depends(require_admin),
) -> PurgeReportOut:
    return await compliance_services.run_gdpr_purge(session, runtime_cfg)


@router.post("/jobs/maintenance", response_model=MaintenanceReportOut)
async def trigger_maintenance(
    session: AsyncSession = Depends(get_db_session),
    _admin: AuthenticatedUser = Depends(require_admin),
) -> MaintenanceReportOut:
    return await compliance_services.run_maintenance_jobs(session)
