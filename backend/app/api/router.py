"""Agrégation des routeurs HTTP v1."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    auth,
    config,
    health,
    initiatives,
    questions,
    references,
    search,
    skills,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(config.router)
api_router.include_router(auth.router)
api_router.include_router(search.router)
api_router.include_router(questions.router)
api_router.include_router(initiatives.router)
api_router.include_router(skills.router)
api_router.include_router(references.router)
api_router.include_router(admin.router)
