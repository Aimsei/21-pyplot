"""Route de configuration publique (sous-ensemble non sensible du runtime)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.core.deps import RuntimeDep

router = APIRouter(tags=["config"])


@router.get("/config/public")
async def public_config(rcfg: RuntimeDep) -> dict[str, Any]:
    return rcfg.public_view()
