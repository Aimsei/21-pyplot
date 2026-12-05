"""Tests unitaires de validation des configurations build et runtime."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config_runtime import RuntimeConfig


def test_runtime_dev_config_is_valid(runtime_config_dev) -> None:
    assert runtime_config_dev.auth.mode == "dev_local"
    assert runtime_config_dev.compliance.expose_individual_rankings is False
    assert len(runtime_config_dev.content_hash()) == 64


def test_hybrid_weights_must_sum_to_one(runtime_config_dev) -> None:
    hw = runtime_config_dev.scoring.hybrid_weights
    assert abs(hw.vector + hw.lexical - 1.0) < 1e-6


def test_source_weights_must_sum_to_one(runtime_config_dev) -> None:
    sw = runtime_config_dev.scoring.source_weights
    assert abs(sw.initiatives + sw.skills + sw.job_description - 1.0) < 1e-6


def test_synergy_threshold_strictly_below_duplicate(runtime_config_dev) -> None:
    init = runtime_config_dev.initiatives
    assert init.synergy_threshold < init.duplicate_threshold


def test_invalid_config_rejected() -> None:
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate({"organization": {"name": "X"}})


def test_expose_individual_rankings_locked_false() -> None:
    # L'invariant RGPD/CSE est verrouillé par Literal[False]
    with pytest.raises(ValidationError):
        RuntimeConfig.model_validate(
            {
                "compliance": {"expose_individual_rankings": True},
            }
        )
