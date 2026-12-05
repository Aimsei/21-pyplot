"""Logique métier shield_fairness — lissage anti-sur-sollicitation (plancher > 0)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from app.core.config_runtime import RuntimeConfig, UrgencyLevel


@dataclass(frozen=True)
class SmoothingResult:
    combined_multiplier: float
    load_7d: int
    weekly_quota_max: int
    is_high_load: bool
    is_focus: bool
    is_urgency_only: bool
    labels: list[str]


def compute_smoothing_multiplier(
    runtime_config: RuntimeConfig,
    *,
    load_7d: int,
    weekly_quota_max: int,
    availability_status: str,
    focus_until: datetime | None,
    urgency_level: UrgencyLevel,
    urgency_allowed: bool,
    now: datetime,
) -> SmoothingResult:
    """Calcule le multiplicateur de lissage. Ne censure jamais totalement (plancher > 0)."""
    curve = runtime_config.shield_fairness.smoothing_curve
    quota = weekly_quota_max or runtime_config.shield_fairness.default_weekly_quota

    is_focus = focus_until is not None and focus_until > now
    is_urgency_only = availability_status == "urgency_only"
    is_high_load = load_7d >= quota * runtime_config.shield_fairness.high_load_badge_ratio

    # Courbe inverse-power : plus la charge est élevée, plus le multiplicateur baisse
    ratio = load_7d / max(1, quota)
    if curve.type == "inverse_power":
        mult = max(
            curve.min_multiplier, 1.0 / (1.0 + curve.overload_steepness * max(0.0, ratio - 1.0))
        )
    else:  # exponential
        mult = max(
            curve.min_multiplier, math.exp(-curve.overload_steepness * max(0.0, ratio - 1.0))
        )

    labels: list[str] = []
    if is_high_load:
        labels.append("Très sollicité cette semaine")
    if is_focus:
        labels.append("En mode Focus")
        mult = min(
            mult,
            curve.focus_urgent_multiplier if urgency_level != "normal" else curve.focus_multiplier,
        )
    if is_urgency_only:
        labels.append("Urgences uniquement")
        if urgency_level == "normal" or not urgency_allowed:
            mult = min(mult, curve.urgent_only_multiplier)

    return SmoothingResult(
        combined_multiplier=round(max(curve.min_multiplier, min(1.0, mult)), 4),
        load_7d=load_7d,
        weekly_quota_max=quota,
        is_high_load=is_high_load,
        is_focus=is_focus,
        is_urgency_only=is_urgency_only,
        labels=labels,
    )
