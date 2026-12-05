"""
Tests déterministes du scoring — le moteur est sans LLM, 100% reproductible.
"""

from __future__ import annotations

import pytest

from app.modules.shield_fairness.service import compute_smoothing_multiplier


class TestSmoothingMultiplier:
    """Valide le comportement du lissage (pas de blocage dur)."""

    def test_below_quota_full_score(self) -> None:
        assert compute_smoothing_multiplier(5, 10) == 1.0

    def test_at_quota_full_score(self) -> None:
        assert compute_smoothing_multiplier(10, 10) == 1.0

    def test_above_quota_reduced_but_not_blocked(self) -> None:
        result = compute_smoothing_multiplier(15, 10)
        assert 0.5 <= result < 1.0, "Le lissage doit réduire sans bloquer"

    def test_high_load_capped_at_factor(self) -> None:
        result = compute_smoothing_multiplier(100, 10)
        assert result >= 0.5, "Le multiplicateur ne descend jamais sous le facteur plancher"

    def test_deterministic_same_input_same_output(self) -> None:
        """Le scoring doit être 100% reproductible."""
        r1 = compute_smoothing_multiplier(12, 10)
        r2 = compute_smoothing_multiplier(12, 10)
        assert r1 == r2
