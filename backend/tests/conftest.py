"""Fixtures pytest partagées (unitaires & intégration PostgreSQL)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.core.config_build import BuildConfig, load_build_config
from app.core.config_runtime import RuntimeConfig, load_runtime_config

REPO_ROOT = Path(__file__).resolve().parents[2]
BUILD_CONFIG_DIR = REPO_ROOT / "config" / "build"
RUNTIME_CONFIG_DIR = REPO_ROOT / "config" / "runtime"


@pytest.fixture(scope="session")
def build_config_light() -> BuildConfig:
    return load_build_config(BUILD_CONFIG_DIR / "build.light.yaml")


@pytest.fixture(scope="session")
def runtime_config_dev() -> RuntimeConfig:
    return load_runtime_config(RUNTIME_CONFIG_DIR / "runtime.dev.yaml")


@pytest.fixture(scope="session")
def test_database_url() -> str | None:
    return os.environ.get("TEST_DATABASE_URL")
