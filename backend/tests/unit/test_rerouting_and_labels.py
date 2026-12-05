"""Tests unitaires des fonctions pures de rerouting et libellés."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from app.core.config_runtime import RuntimeConfig
from app.modules.initiatives.services import _status_label
from app.modules.questions_rerouting.services import (
    compute_rerouting_adjustments,
    format_validity_label,
)
from app.modules.search_matching.services import _acronym_boost


def test_rerouting_adjustments_positive_bonus(runtime_config_dev: RuntimeConfig) -> None:
    ref = uuid.uuid4()
    inputs = [(uuid.uuid4(), 0.9, ref, "resolved", [uuid.uuid4()])]
    out = compute_rerouting_adjustments(runtime_config_dev, inputs)
    assert ref in out
    bonus, reasons = out[ref]
    assert bonus > 0
    assert reasons


def test_rerouting_adjustments_penalty_for_redirector(runtime_config_dev: RuntimeConfig) -> None:
    ref = uuid.uuid4()
    redirector = uuid.uuid4()
    inputs = [(uuid.uuid4(), 0.8, ref, "resolved", [redirector])]
    out = compute_rerouting_adjustments(runtime_config_dev, inputs)
    assert redirector in out
    penalty, _ = out[redirector]
    assert penalty < 0


def test_rerouting_adjustments_below_threshold_ignored(runtime_config_dev: RuntimeConfig) -> None:
    ref = uuid.uuid4()
    inputs = [(uuid.uuid4(), 0.1, ref, "resolved", [])]
    out = compute_rerouting_adjustments(runtime_config_dev, inputs)
    assert out == {}


def test_format_validity_label_cases() -> None:
    now = datetime.now(UTC)
    assert format_validity_label(
        is_temporary=False, is_expired=False, expires_at=None, now=now
    ) == ("Référence figée")
    assert (
        format_validity_label(is_temporary=True, is_expired=True, expires_at=None, now=now)
        == "Temporaire — expirée"
    )
    future = now + timedelta(days=10)
    label = format_validity_label(is_temporary=True, is_expired=False, expires_at=future, now=now)
    assert "valide jusqu'au" in label
    assert format_validity_label(is_temporary=True, is_expired=False, expires_at=None, now=now) == (
        "Temporaire"
    )


def test_acronym_boost_exact_synonym() -> None:
    score = _acronym_boost({"ml-kem"}, ["ML-KEM", "Kyber"], "Cryptographie post-quantique")
    assert score == 0.92


def test_acronym_boost_no_overlap() -> None:
    assert _acronym_boost({"zzzz"}, ["ML-KEM"], "Cryptographie") == 0.0


def test_status_label(runtime_config_dev: RuntimeConfig) -> None:
    assert _status_label(runtime_config_dev, "idea") == "Idée"
    assert _status_label(runtime_config_dev, "unknown_status") == "unknown_status"


def test_validate_focus_window(runtime_config_dev: RuntimeConfig) -> None:
    from datetime import timedelta

    from app.modules.shield_fairness.services import validate_focus_window

    now = datetime.now(UTC)
    # Non-focus => None
    assert (
        validate_focus_window(
            runtime_config_dev,
            role="expert",
            availability_status="open",
            focus_until=None,
            now=now,
        )
        is None
    )
    # Focus sans date => durée par défaut
    default_end = validate_focus_window(
        runtime_config_dev,
        role="intern",
        availability_status="focus",
        focus_until=None,
        now=now,
    )
    assert default_end is not None
    assert default_end > now
    assert (default_end - now).days <= 3  # intern max 3 jours
    # Focus avec date passée => erreur
    from app.core.errors import AppError

    try:
        validate_focus_window(
            runtime_config_dev,
            role="expert",
            availability_status="focus",
            focus_until=now - timedelta(days=1),
            now=now,
        )
        raise AssertionError("AppError attendue pour une date passée")
    except AppError:
        pass
    # Focus avec date trop lointaine => erreur de dépassement
    try:
        validate_focus_window(
            runtime_config_dev,
            role="expert",
            availability_status="focus",
            focus_until=now + timedelta(days=365),
            now=now,
        )
        raise AssertionError("AppError attendue pour dépassement de la durée max")
    except AppError:
        pass
    # Focus avec date valide dans la limite => retournée telle quelle
    ok = validate_focus_window(
        runtime_config_dev,
        role="expert",
        availability_status="focus",
        focus_until=now + timedelta(days=5),
        now=now,
    )
    assert ok is not None
    assert (ok - now).days == 5
