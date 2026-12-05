"""
Logging structuré — jamais de données sensibles ni de contenu de projets classifiés.

Utilise structlog pour des logs JSON en production, lisibles en développement.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def _redact_sensitive(_: Any, __: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """Masque les champs potentiellement sensibles dans les logs."""
    sensitive_keys = {
        "password", "token", "secret", "authorization", "cookie",
        "jwt", "api_key", "private_key", "content", "body",
    }
    for key in list(event_dict.keys()):
        if any(s in key.lower() for s in sensitive_keys):
            event_dict[key] = "[REDACTED]"
    return event_dict


def setup_logging(level: str = "INFO") -> None:
    """Configure le logging structuré pour toute l'application."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            _redact_sensitive,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.BoundLogger:
    """Retourne un logger structuré nommé."""
    return structlog.get_logger(name)
