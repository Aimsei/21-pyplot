"""Paramètres d'environnement techniques (secrets & chemins uniquement)."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[3]


class EnvSettings(BaseSettings):
    """Variables injectées par l'environnement ou Docker secrets (jamais de règles métier)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = (
        "postgresql+asyncpg://relations_app:change_me_dev_only@localhost:5432/relations"
    )
    embeddings_service_url: str = "http://localhost:8001"
    embeddings_timeout_seconds: float = 15.0
    build_config_path: Path = _REPO_ROOT / "config" / "build" / "build.yaml"
    runtime_config_path: Path = _REPO_ROOT / "config" / "runtime" / "runtime.dev.yaml"
    log_level: str = "INFO"

    # Secrets OIDC (uniquement si auth.mode == "oidc")
    oidc_client_secret: str | None = None
    oidc_jwks_json: str | None = None
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    def parsed_cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
