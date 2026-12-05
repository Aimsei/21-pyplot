"""Paramètres d'environnement techniques (secrets & chemins uniquement).

Aucune règle métier ici : tout ce qui est configurable par le client vit dans
`runtime.yaml` (voir `config_runtime.py`).
"""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[3]


class EnvSettings(BaseSettings):
    """Variables injectées par l'environnement ou Docker secrets."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = (
        "postgresql+asyncpg://expert_finder:devpassword@localhost:5432/expert_finder"
    )
    embeddings_service_url: str = "http://localhost:8001"
    embeddings_timeout_seconds: float = 15.0
    build_config_path: Path = _REPO_ROOT / "config" / "build" / "build.yaml"
    runtime_config_path: Path = _REPO_ROOT / "config" / "runtime" / "runtime.dev.yaml"
    log_level: str = "INFO"
    seed_demo_data: bool = False

    # Secrets OIDC (uniquement si auth.mode == "oidc")
    oidc_client_secret: str | None = None
    oidc_jwks_json: str | None = None
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    # Pool de connexions PostgreSQL (scalabilité)
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_recycle: int = 3600
    db_pool_timeout: int = 30

    def parsed_cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
