"""Fixtures pytest communes (configs de test, sans base de données)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.config_build import BuildConfig, load_build_config
from app.core.config_runtime import RuntimeConfig, load_runtime_config

_REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def build_config_light() -> BuildConfig:
    return load_build_config(_REPO_ROOT / "config" / "build" / "build.light.yaml")


@pytest.fixture(scope="session")
def runtime_config_dev() -> RuntimeConfig:
    return load_runtime_config(_REPO_ROOT / "config" / "runtime" / "runtime.dev.yaml")
