"""
Routeur API — domaine auth & config publique.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.config import get_config

router = APIRouter(prefix="/api/v1", tags=["config"])


@router.get("/config/public")
async def get_public_config() -> dict[str, object]:
    """Expose le sous-ensemble non sensible de la config runtime au frontend."""
    return get_config().public_view()


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
