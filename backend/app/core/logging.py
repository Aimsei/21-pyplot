"""Journalisation JSON structurée sans fuite de contenu sensible ni donnée nominative."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

_FORBIDDEN_KEYS = frozenset(
    {
        "full_description",
        "password",
        "secret",
        "authorization",
        "token",
        "question_text",
        "resolution_notes",
        "email",
    }
)


class SafeJsonFormatter(logging.Formatter):
    """Formateur JSON filtrant automatiquement tout champ potentiellement sensible."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra_fields = getattr(record, "structured", None)
        if isinstance(extra_fields, dict):
            for key, value in extra_fields.items():
                if key.lower() in _FORBIDDEN_KEYS:
                    payload[key] = "[REDACTED]"
                else:
                    payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure le logger racine en JSON structuré sur stdout."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(SafeJsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
