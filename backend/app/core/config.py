"""
Configuration runtime — chargement, validation et accès global.

La config est chargée depuis un fichier YAML monté en volume (lecture seule),
validée contre le schéma JSON strict, et rendue immutable.
Le serveur refuse de démarrer si une règle critique est invalide.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import ValidationError, validate


class ConfigError(Exception):
    """Erreur critique de configuration — empêche le démarrage du serveur."""


class RuntimeConfig:
    """Accès typé et immutable à la configuration runtime validée."""

    def __init__(self, raw: dict[str, Any], schema: dict[str, Any]) -> None:
        try:
            validate(instance=raw, schema=schema)
        except ValidationError as exc:
            raise ConfigError(
                f"Configuration runtime invalide: {exc.message} "
                f"(chemin: {'/'.join(str(p) for p in exc.absolute_path)})"
            ) from exc
        self._raw = raw

    @property
    def identity(self) -> dict[str, Any]:
        return self._raw["identity"]

    @property
    def governance(self) -> dict[str, Any]:
        return self._raw["governance"]

    @property
    def shield(self) -> dict[str, Any]:
        return self._raw["shield"]

    @property
    def compliance(self) -> dict[str, Any]:
        return self._raw["compliance"]

    @property
    def scoring_weights(self) -> dict[str, Any]:
        return self._raw["scoring_weights"]

    def public_view(self) -> dict[str, Any]:
        """Sous-ensemble non sensible exposé au frontend via endpoint dédié."""
        return {
            "governance": {
                "idea_publication_mode": self.governance["idea_publication_mode"],
                "confidentiality_levels_enabled": self.governance["confidentiality_levels_enabled"],
                "status_labels": self.governance.get("status_labels", {}),
                "archive_requires_reason": self.governance.get("archive_requires_reason", False),
            },
            "shield": {
                "default_weekly_quota": self.shield["default_weekly_quota"],
                "focus_max_duration_days_by_role": self.shield["focus_max_duration_days_by_role"],
            },
            "compliance": {
                "temporary_question_default_ttl_days": self.compliance.get(
                    "temporary_question_default_ttl_days", 90
                ),
            },
            "messaging_default_tool": self.identity["messaging"]["default_tool"],
        }


def load_runtime_config(
    config_path: str | Path | None = None,
    schema_path: str | Path | None = None,
) -> RuntimeConfig:
    """Charge et valide la configuration runtime depuis le disque.

    Par défaut, cherche dans /etc/expert-finder/runtime.yaml (monté en volume)
    et le schéma embarqué dans le package.
    """
    if config_path is None:
        config_path = os.environ.get(
            "RUNTIME_CONFIG_PATH",
            "/etc/expert-finder/runtime.yaml",
        )
    if schema_path is None:
        schema_path = (
            Path(__file__).resolve().parents[3]
            / "config"
            / "runtime"
            / "runtime.schema.json"
        )

    config_file = Path(config_path)
    if not config_file.exists():
        raise ConfigError(
            f"Fichier de configuration runtime introuvable: {config_file}. "
            "Montez le dossier de config en lecture seule dans le conteneur."
        )

    raw = yaml.safe_load(config_file.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ConfigError("La configuration runtime doit être un objet YAML valide.")

    schema_file = Path(schema_path)
    if not schema_file.exists():
        raise ConfigError(f"Schéma de validation introuvable: {schema_file}")
    schema = json.loads(schema_file.read_text(encoding="utf-8"))

    return RuntimeConfig(raw=raw, schema=schema)


@lru_cache(maxsize=1)
def get_config() -> RuntimeConfig:
    """Singleton de configuration — chargé une seule fois au démarrage."""
    return load_runtime_config()
