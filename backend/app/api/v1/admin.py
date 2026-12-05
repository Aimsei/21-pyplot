"""Routes d'administration (config active, purge RGPD) — réservées au rôle admin."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.api.deps_auth import CurrentUser
from app.core.deps import DbSession, RuntimeDep
from app.core.errors import ForbiddenError
from app.modules.auth_acl.services import require_roles
from app.modules.compliance_jobs.services import run_gdpr_purge, run_maintenance_jobs

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/config/runtime")
async def runtime_config_view(rcfg: RuntimeDep, user: CurrentUser) -> dict[str, Any]:
    require_roles(user, ("admin",))
    return {"content_hash": rcfg.content_hash(), "config": rcfg.model_dump(mode="json")}


@router.post("/compliance/purge-gdpr")
async def purge_gdpr(db: DbSession, rcfg: RuntimeDep, user: CurrentUser) -> dict[str, int]:
    require_roles(user, ("admin",))
    result = await run_gdpr_purge(db, rcfg)
    await db.commit()
    return result


@router.post("/compliance/maintenance")
async def maintenance(db: DbSession, user: CurrentUser) -> dict[str, int]:
    require_roles(user, ("admin",))
    result = await run_maintenance_jobs(db)
    await db.commit()
    return result
