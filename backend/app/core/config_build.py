"""Schéma Pydantic v2 et chargeur de la configuration BUILD (`build.yaml`).

Utilisée UNIQUEMENT au moment du `docker build` : modèle d'embedding figé,
ports internes, branding. Aucun secret ni règle métier modifiable ici.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class AppInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = "expert-finder"
    version: str = "1.0.0"
    environment_profile: Literal["dev", "prod", "light"] = "dev"


class EmbeddingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["fastembed", "sentence_transformers", "hash_local"]
    model_name: str
    dimension: int = Field(gt=0, le=4096)
    device: Literal["cpu", "cuda"] = "cpu"
    max_seq_length: int = Field(default=512, gt=0)
    normalize_embeddings: bool = True
    cache_dir: str = "/models"
    offline_at_runtime: bool = True


class ConnectorsBuildConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enable_ldap_driver: bool = False
    enable_kerberos: bool = False
    enable_sharepoint_sdk: bool = False


class PortsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    backend_internal: int = 8000
    embeddings_internal: int = 8001
    frontend_http: int = 8080
    db_internal: int = 5432


class BrandingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_app_title: str = "Expert Finder"


class HnswIndexConfig(BaseModel):
    """Paramètres de l'index HNSW pgvector (m, ef_construction, ef_search)."""

    model_config = ConfigDict(extra="forbid")

    m: int = Field(default=16, ge=4, le=64)
    ef_construction: int = Field(default=64, ge=16, le=512)
    ef_search: int = Field(default=100, ge=40, le=800)


class BuildConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app: AppInfo
    embedding: EmbeddingConfig
    connectors_build: ConnectorsBuildConfig = Field(default_factory=ConnectorsBuildConfig)
    ports: PortsConfig = Field(default_factory=PortsConfig)
    branding: BrandingConfig = Field(default_factory=BrandingConfig)
    hnsw: HnswIndexConfig = Field(default_factory=HnswIndexConfig)


def load_build_config(path: Path) -> BuildConfig:
    """Charge et valide le fichier YAML de configuration build."""
    if not path.exists():
        raise FileNotFoundError(f"Fichier de configuration BUILD introuvable : {path}")
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"Le fichier BUILD doit être un mapping YAML valide : {path}")
    return BuildConfig.model_validate(raw)
