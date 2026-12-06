"""Tests unitaires déterministes du scoring boîte blanche, fraîcheur, lissage et rerouting."""

from __future__ import annotations

import uuid
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from app.core.config_runtime import RuntimeConfig
from app.core.errors import AppError
from app.modules.questions_rerouting.services import compute_rerouting_adjustments
from app.modules.search_matching.services import (
    compute_freshness_factor,
    compute_hierarchy_factor,
    compute_hybrid_score,
)
from app.modules.shield_fairness.services import (
    compute_focus_cooldown_until,
    compute_smoothing_multiplier,
    validate_focus_window,
)


def test_hybrid_score_weighting() -> None:
    score = compute_hybrid_score(0.8, 0.4, vector_weight=0.65, lexical_weight=0.35)
    assert pytest.approx(score, abs=1e-6) == 0.65 * 0.8 + 0.35 * 0.4


def test_freshness_monotonic_and_bounded() -> None:
    now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    today = compute_freshness_factor(now, now=now)
    one_year = compute_freshness_factor(now - timedelta(days=365), now=now)
    five_years = compute_freshness_factor(now - timedelta(days=365 * 5), now=now)
    assert today == 1.0
    assert 0.5 < five_years < one_year < today
    assert pytest.approx(one_year, abs=0.01) == 0.852


def test_smoothing_protects_overloaded_expert_without_censorship(
    runtime_config_dev: RuntimeConfig,
) -> None:
    now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    light = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=1,
        weekly_quota_max=5,
        availability_status="open",
        focus_until=None,
        now=now,
    )
    heavy = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=6,
        weekly_quota_max=5,
        availability_status="open",
        focus_until=None,
        now=now,
    )
    extreme = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=999,
        weekly_quota_max=5,
        availability_status="open",
        focus_until=None,
        now=now,
    )
    assert light.is_heavily_solicited is False
    assert heavy.is_heavily_solicited is True
    assert "Très sollicité cette semaine" in heavy.badges
    assert heavy.combined_multiplier < light.combined_multiplier
    # Ne censure jamais un expert unique (> 0 garanti)
    assert (
        extreme.load_multiplier >= runtime_config_dev.shield_fairness.smoothing_curve.min_multiplier
    )
    assert extreme.combined_multiplier > 0.0


def test_expired_focus_is_automatically_treated_as_open(
    runtime_config_dev: RuntimeConfig,
) -> None:
    now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    active = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=0,
        weekly_quota_max=5,
        availability_status="focus",
        focus_until=now + timedelta(days=2),
        now=now,
    )
    expired = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=0,
        weekly_quota_max=5,
        availability_status="focus",
        focus_until=now - timedelta(hours=1),
        now=now,
    )
    assert active.effective_availability == "focus"
    assert active.availability_multiplier < 0.5
    assert expired.effective_availability == "open"
    assert expired.availability_multiplier == 1.0


def test_urgent_only_restores_multiplier_only_when_authorized(
    runtime_config_dev: RuntimeConfig,
) -> None:
    now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    normal = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=0,
        weekly_quota_max=5,
        availability_status="urgent_only",
        focus_until=None,
        urgency_level="normal",
        now=now,
    )
    urg_denied = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=0,
        weekly_quota_max=5,
        availability_status="urgent_only",
        focus_until=None,
        urgency_level="high",
        urgency_allowed=False,
        now=now,
    )
    urg_ok = compute_smoothing_multiplier(
        runtime_config_dev,
        load_7d=0,
        weekly_quota_max=5,
        availability_status="urgent_only",
        focus_until=None,
        urgency_level="high",
        urgency_allowed=True,
        now=now,
    )
    assert normal.availability_multiplier < 1.0
    assert urg_denied.availability_multiplier == normal.availability_multiplier
    assert urg_ok.availability_multiplier == 1.0


def test_validate_focus_window_respects_role_caps(runtime_config_dev: RuntimeConfig) -> None:
    now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    # Intern plafonné à 3 jours
    default_intern = validate_focus_window(
        runtime_config_dev, role="intern", availability_status="focus", focus_until=None, now=now
    )
    assert default_intern == now + timedelta(days=3)

    with pytest.raises(AppError):
        validate_focus_window(
            runtime_config_dev,
            role="intern",
            availability_status="focus",
            focus_until=now + timedelta(days=5),
            now=now,
        )

    # Manager autorisé jusqu'à 14 jours
    mgr_ok = validate_focus_window(
        runtime_config_dev,
        role="manager",
        availability_status="focus",
        focus_until=now + timedelta(days=14),
        now=now,
    )
    assert mgr_ok == now + timedelta(days=14)

    # Date passée rejetée
    with pytest.raises(AppError):
        validate_focus_window(
            runtime_config_dev,
            role="employee",
            availability_status="focus",
            focus_until=now - timedelta(minutes=10),
            now=now,
        )


def test_validate_focus_window_utc_end_of_day_boundary(runtime_config_dev: RuntimeConfig) -> None:
    # À 08:00 UTC, l'UI `<input type="date" max={today + 7}>` envoie `YYYY-MM-DDT23:59:00Z`
    morning = datetime(2026, 12, 6, 8, 0, tzinfo=UTC)
    max_day_eod = datetime(2026, 12, 13, 23, 59, tzinfo=UTC)  # +7 jours fin de journée
    accepted = validate_focus_window(
        runtime_config_dev,
        role="employee",
        availability_status="focus",
        focus_until=max_day_eod,
        now=morning,
    )
    assert accepted == max_day_eod

    # J + max_days + 1 (00:00 UTC) reste strictement refusé
    day_after = datetime(2026, 12, 14, 0, 0, tzinfo=UTC)
    with pytest.raises(AppError, match="plafonné à 7 jours"):
        validate_focus_window(
            runtime_config_dev,
            role="employee",
            availability_status="focus",
            focus_until=day_after,
            now=morning,
        )


def test_validate_focus_cooldown_rules(runtime_config_dev: RuntimeConfig) -> None:
    # runtime.dev.yaml définit cooldown_days_between_focus = 7
    now = datetime(2026, 12, 10, 10, 0, tzinfo=UTC)

    # 1. Sortie de Focus il y a 2 jours -> bloqué pendant encore 5 jours
    ended_2d_ago = now - timedelta(days=2)
    unlock = compute_focus_cooldown_until(
        runtime_config_dev,
        current_status="open",
        last_focus_ended_at=ended_2d_ago,
        now=now,
    )
    assert unlock == ended_2d_ago + timedelta(days=7)
    with pytest.raises(AppError, match="carence"):
        validate_focus_window(
            runtime_config_dev,
            role="employee",
            availability_status="focus",
            focus_until=now + timedelta(days=2),
            current_status="open",
            last_focus_ended_at=ended_2d_ago,
            now=now,
        )

    # 2. Déjà en Focus actif : ajuster quota/date reste autorisé (pas bloqué par la carence)
    active_until = now + timedelta(days=3)
    updated = validate_focus_window(
        runtime_config_dev,
        role="employee",
        availability_status="focus",
        focus_until=now + timedelta(days=5),
        current_status="focus",
        current_focus_until=active_until,
        last_focus_ended_at=now - timedelta(days=1),
        now=now,
    )
    assert updated == now + timedelta(days=5)

    # 3. Focus expiré hier (avant exécution du cron) -> carence déclenchée !
    expired_yesterday = now - timedelta(days=1)
    with pytest.raises(AppError, match="carence"):
        validate_focus_window(
            runtime_config_dev,
            role="employee",
            availability_status="focus",
            focus_until=now + timedelta(days=2),
            current_status="focus",
            current_focus_until=expired_yesterday,
            now=now,
        )

    # 4. Après écoulement complet des 7 jours -> réactivation autorisée
    ended_8d_ago = now - timedelta(days=8)
    assert (
        compute_focus_cooldown_until(
            runtime_config_dev,
            current_status="open",
            last_focus_ended_at=ended_8d_ago,
            now=now,
        )
        is None
    )
    ok = validate_focus_window(
        runtime_config_dev,
        role="employee",
        availability_status="focus",
        focus_until=now + timedelta(days=4),
        current_status="open",
        last_focus_ended_at=ended_8d_ago,
        now=now,
    )
    assert ok == now + timedelta(days=4)

    # 5. Cooldown désactivé (0 jour) -> réactivation immédiate autorisée
    raw = runtime_config_dev.model_dump()
    raw["shield_fairness"]["focus_mode"]["cooldown_days_between_focus"] = 0
    no_cd_cfg = RuntimeConfig.model_validate(raw)
    assert validate_focus_window(
        no_cd_cfg,
        role="employee",
        availability_status="focus",
        focus_until=now + timedelta(days=2),
        current_status="open",
        last_focus_ended_at=now - timedelta(minutes=5),
        now=now,
    ) == now + timedelta(days=2)


def test_rerouting_adjustments_reward_final_and_penalize_intermediary(
    runtime_config_dev: RuntimeConfig,
) -> None:
    u_wrong = uuid.uuid4()
    u_mid = uuid.uuid4()
    u_final = uuid.uuid4()
    qid = uuid.uuid4()

    adj = compute_rerouting_adjustments(
        runtime_config_dev,
        [(qid, 0.85, u_final, "resolved", [u_wrong, u_mid])],
    )
    assert adj[u_final][0] > 0.0
    assert adj[u_wrong][0] < 0.0
    assert adj[u_mid][0] < 0.0

    # Question trop éloignée ignorée
    far = compute_rerouting_adjustments(
        runtime_config_dev,
        [(qid, 0.15, u_final, "resolved", [u_wrong])],
    )
    assert far == {}


def test_hierarchy_protection_only_dampens_generic_queries(
    runtime_config_dev: RuntimeConfig,
) -> None:
    generic_dir = compute_hierarchy_factor(
        runtime_config_dev, target_hierarchy_level=5, hybrid_score=0.40
    )
    sharp_dir = compute_hierarchy_factor(
        runtime_config_dev, target_hierarchy_level=5, hybrid_score=0.88
    )
    generic_ic = compute_hierarchy_factor(
        runtime_config_dev, target_hierarchy_level=3, hybrid_score=0.40
    )
    assert generic_dir < 1.0
    assert sharp_dir == 1.0
    assert generic_ic == 1.0

    raw = deepcopy(runtime_config_dev.model_dump())
    raw["scoring"]["hierarchy_protection"]["enabled"] = False
    disabled_cfg = RuntimeConfig.model_validate(raw)
    assert (
        compute_hierarchy_factor(disabled_cfg, target_hierarchy_level=5, hybrid_score=0.40) == 1.0
    )
