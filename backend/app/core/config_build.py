"""Schéma Pydantic v2 et chargeur de la configuration BUILD (`build.yaml`).

Ce fichier est figé à la phase de compilation (`docker build`) et ne contient
aucun secret, aucune URL interne client ni aucune règle métier runtime.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class BuildAppInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    environment_profile: Literal["dev", "prod", "airgapped"] = "dev"


class BuildEmbeddingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["hash_local", "fastembed", "sentence_transformers"]
    model_name: str = Field(min_length=1)
    dimension: int = Field(ge=64, le=4096)
    device: Literal["cpu", "cuda"] = "cpu"
    max_seq_length: int = Field(default=512, ge=64, le=8192)
    normalize_embeddings: bool = True
    cache_dir: str = "/models"
    offline_at_runtime: bool = True


class BuildConnectorsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enable_ldap_driver: bool = False
    enable_kerberos: bool = False
    enable_sharepoint_sdk: bool = False


class BuildPortsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    backend_internal: int = Field(default=8000, ge=1024, le=65535)
    embeddings_internal: int = Field(default=8001, ge=1024, le=65535)
    frontend_http: int = Field(default=8080, ge=80, le=65535)
    db_internal: int = Field(default=5432, ge=1024, le=65535)


class BuildBrandingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_app_title: str = "Plateforme Relations"


class BuildConfig(BaseModel):
    """Configuration complète figée au moment du build Docker."""

    model_config = ConfigDict(extra="forbid")

    app: BuildAppInfo
    embedding: BuildEmbeddingConfig
    connectors_build: BuildConnectorsConfig = Field(default_factory=BuildConnectorsConfig)
    ports: BuildPortsConfig = Field(default_factory=BuildPortsConfig)
    branding: BuildBrandingConfig = Field(default_factory=BuildBrandingConfig)


def load_build_config(path: Path) -> BuildConfig:
    """Charge et valide strictement le fichier YAML de configuration build."""
    if not path.exists():
        raise FileNotFoundError(f"Fichier de configuration BUILD introuvable : {path}")
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"Le fichier BUILD doit être un mapping YAML valide : {path}")
    return BuildConfig.model_validate(raw)
