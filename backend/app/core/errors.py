"""
Gestion centralisée des erreurs applicatives.

Toutes les erreurs métier lèvent une AppError que le handler FastAPI
traduit en réponse HTTP structurée.
"""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Erreur applicative de base avec code HTTP et détails structurés."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class NotFoundError(AppError):
    status_code = 404
    error_code = "not_found"


class ForbiddenError(AppError):
    status_code = 403
    error_code = "forbidden"


class UnauthorizedError(AppError):
    status_code = 401
    error_code = "unauthorized"


class ValidationError_(AppError):
    status_code = 422
    error_code = "validation_error"


class ConflictError(AppError):
    status_code = 409
    error_code = "conflict"
