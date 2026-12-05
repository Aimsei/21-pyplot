"""Tests unitaires du scoring hybride et du lissage anti-sur-sollicitation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.core.config_runtime import RuntimeConfig
from app.modules.search_matching.services import (
    compute_freshness_factor,
    compute_hierarchy_factor,
    compute_hybrid_score,
)
from app.modules.shield_fairness.services import compute_smoothing_multiplier


def test_hybrid_score_bounds() -> None:
    assert compute_hybrid_score(1.0, 1.0) == 1.0
    assert compute_hybrid_score(0.0, 0.0) == 0.0
    assert 0.0 <= compute_hybrid_score(0.8, 0.2) <= 1.0


def test_freshness_decays_over_time() -> None:
    now = datetime.now(UTC)
    recent = compute_freshness_factor(now - timedelta(days=1), now=now)
    old = compute_freshness_factor(now - timedelta(days=365 * 3), now=now)
    assert recent > old
    assert 0.5 <= old <= 1.0


def test_freshness_no_date() -> None:
    now = datetime.now(UTC)
    val = compute_freshness_factor(None, now=now)
    assert 0.5 <= val <= 1.0


def test_hierarchy_factor_no_penalty_on_sharp_match(runtime_config_dev: RuntimeConfig) -> None:
    assert (
        compute_hierarchy_factor(runtime_config_dev, target_hierarchy_level=5, hybrid_score=0.9)
        == 1.0
    )


def test_hierarchy_factor_penalty_on_generic(runtime_config_dev: RuntimeConfig) -> None:
    val = compute_hierarchy_factor(runtime_config_dev, target_hierarchy_level=5, hybrid_score=0.3)
    assert val < 1.0
    assert val >= 0.65


def test_smoothing_never_zero(runtime_config_dev: RuntimeConfig) -> None:
    now = datetime.now(UTC)
    result = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=50,
        weekly_quota_max=5,
        availability_status="available",
        focus_until=None,
        urgency_level="normal",
        urgency_allowed=True,
        now=now,
    )
    # Plancher > 0 : jamais de censure totale
    assert result.combined_multiplier > 0.0
    assert result.is_high_load is True


def test_smoothing_focus_mode(runtime_config_dev: RuntimeConfig) -> None:
    now = datetime.now(UTC)
    result = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=0,
        weekly_quota_max=5,
        availability_status="focus",
        focus_until=now + timedelta(days=3),
        urgency_level="normal",
        urgency_allowed=True,
        now=now,
    )
    assert result.is_focus is True
    assert result.combined_multiplier <= 0.25


def test_smoothing_urgency_only_blocks_normal(runtime_config_dev: RuntimeConfig) -> None:
    now = datetime.now(UTC)
    result = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=0,
        weekly_quota_max=5,
        availability_status="urgency_only",
        focus_until=None,
        urgency_level="normal",
        urgency_allowed=True,
        now=now,
    )
    assert result.is_urgency_only is True
    assert result.combined_multiplier <= 0.40
