"""Tests unitaires de validation stricte (fail-fast) des configs Build et Runtime."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config_build import load_build_config
from app.core.config_runtime import RuntimeConfig, load_runtime_config

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_all_committed_build_configs_are_valid() -> None:
    for filename, expected_provider, expected_dim in [
        ("build.yaml", "fastembed", 384),
        ("build.prod.yaml", "sentence_transformers", 1024),
        ("build.light.yaml", "hash_local", 384),
    ]:
        cfg = load_build_config(REPO_ROOT / "config" / "build" / filename)
        assert cfg.embedding.provider == expected_provider
        assert cfg.embedding.dimension == expected_dim
        assert cfg.embedding.offline_at_runtime is True


def test_all_committed_runtime_configs_are_valid() -> None:
    dev = load_runtime_config(REPO_ROOT / "config" / "runtime" / "runtime.dev.yaml")
    assert dev.auth.mode == "dev_local"
    assert dev.compliance.expose_individual_rankings is False
    assert dev.compliance.solicitation_nominative_ttl_days == 30

    example = load_runtime_config(REPO_ROOT / "config" / "runtime" / "runtime.example.yaml")
    assert example.auth.mode == "oidc"
    assert example.compliance.expose_individual_rankings is False


def test_missing_runtime_config_fails_fast(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_runtime_config(tmp_path / "does_not_exist.yaml")


def test_runtime_rejects_individual_ranking_invariant(runtime_config_dev: RuntimeConfig) -> None:
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["compliance"]["expose_individual_rankings"] = True
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(raw)


def test_runtime_rejects_invalid_weight_sums(runtime_config_dev: RuntimeConfig) -> None:
    raw_h = deepcopy(runtime_config_dev.model_dump())
    raw_h["scoring"]["hybrid_weights"] = {"vector": 0.7, "lexical": 0.5}
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(raw_h)

    raw_s = deepcopy(runtime_config_dev.model_dump())
    raw_s["scoring"]["source_weights"] = {
        "initiatives": 0.5,
        "skills": 0.5,
        "job_description": 0.2,
    }
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(raw_s)


def test_runtime_rejects_zero_min_multiplier_no_censorship(
    runtime_config_dev: RuntimeConfig,
) -> None:
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["shield_fairness"]["smoothing_curve"]["min_multiplier"] = 0.0
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(raw)


def test_runtime_rejects_inverted_similarity_thresholds(
    runtime_config_dev: RuntimeConfig,
) -> None:
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["initiatives"]["synergy_threshold"] = 0.90
    raw["initiatives"]["duplicate_threshold"] = 0.85
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(raw)


def test_runtime_rejects_oidc_without_issuer(runtime_config_dev: RuntimeConfig) -> None:
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["auth"]["mode"] = "oidc"
    raw["auth"]["oidc"]["issuer_url"] = None
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(raw)


def test_runtime_rejects_unknown_fields(runtime_config_dev: RuntimeConfig) -> None:
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["unexpected_client_hack"] = True
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(raw)


def test_runtime_content_hash_changes_on_modification(runtime_config_dev: RuntimeConfig) -> None:
    h1 = runtime_config_dev.content_hash()
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["initiatives"]["manager_validation_required"] = not raw["initiatives"][
        "manager_validation_required"
    ]
    h2 = RuntimeConfig.model_validate(raw).content_hash()
    assert h1 != h2
