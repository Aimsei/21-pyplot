"""Exceptions applicatives typées et gestionnaires HTTP FastAPI."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import ProgrammingError

logger = logging.getLogger(__name__)

# Codes PostgreSQL : 42P01 (undefined_table), 42703 (undefined_column)
_SCHEMA_DRIFT_SQLSTATES = frozenset({"42P01", "42703"})


def _extract_sqlstate(exc: ProgrammingError) -> str | None:
    """Extrait le SQLSTATE PostgreSQL d'une ProgrammingError asyncpg/psycopg."""
    orig = exc.orig
    for candidate in (orig, getattr(orig, "__cause__", None)):
        code = getattr(candidate, "sqlstate", None)
        if isinstance(code, str):
            return code
    return None


class AppError(Exception):
    """Erreur métier générique traduite proprement en réponse JSON."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "bad_request",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class NotFoundError(AppError):
    """Ressource introuvable — également utilisé pour masquer les objets `restricted` (anti-fuite)."""

    def __init__(self, message: str = "Ressource introuvable.") -> None:
        super().__init__(message, status_code=status.HTTP_404_NOT_FOUND, code="not_found")


class ForbiddenError(AppError):
    """Action refusée par les règles de rôle ou la matrice d'urgence."""

    def __init__(self, message: str = "Action non autorisée.") -> None:
        super().__init__(message, status_code=status.HTTP_403_FORBIDDEN, code="forbidden")


class UnauthorizedError(AppError):
    """Authentification absente ou invalide."""

    def __init__(self, message: str = "Authentification requise.") -> None:
        super().__init__(message, status_code=status.HTTP_401_UNAUTHORIZED, code="unauthorized")


class ConflictError(AppError):
    """Conflit métier (doublon d'identifiant, transition d'état invalide)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=status.HTTP_409_CONFLICT, code="conflict")


class ServiceUnavailableError(AppError):
    """Dépendance interne indisponible (ex: conteneur d'embeddings saturé)."""

    def __init__(self, message: str = "Service interne temporairement indisponible.") -> None:
        super().__init__(
            message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="service_unavailable",
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Enregistre les handlers JSON globaux sur l'application FastAPI."""

    @app.exception_handler(AppError)
    async def _handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(ProgrammingError)
    async def _handle_programming_error(_request: Request, exc: ProgrammingError) -> JSONResponse:
        sqlstate = _extract_sqlstate(exc)
        if sqlstate in _SCHEMA_DRIFT_SQLSTATES:
            logger.warning(
                "Schéma PostgreSQL non initialisé ou obsolète détecté",
                extra={"structured": {"sqlstate": sqlstate}},
            )
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "error": {
                        "code": "database_schema_outdated",
                        "message": (
                            "Schéma PostgreSQL non initialisé ou obsolète. "
                            "Exécutez « make migrate » (alembic upgrade head)."
                        ),
                    }
                },
            )
        raise exc
