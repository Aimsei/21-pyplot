"""Tests unitaires du pre-filtering ACL et de la matrice d'urgences."""

from __future__ import annotations

import uuid

from app.core.config_runtime import RuntimeConfig
from app.modules.auth_acl.services import (
    check_urgency_permission,
    initiative_access_level,
    sql_private_initiative_filter,
    sql_public_initiative_filter,
    sql_visible_initiative_filter,
)


def test_public_initiative_always_full_access() -> None:
    assert initiative_access_level([], "public", []) == "full"


def test_summary_only_without_group_is_summary() -> None:
    assert initiative_access_level([], "summary_only", [uuid.uuid4()]) == "summary"


def test_summary_only_with_group_is_full() -> None:
    gid = uuid.uuid4()
    assert initiative_access_level([gid], "summary_only", [gid]) == "full"


def test_restricted_without_group_is_none() -> None:
    assert initiative_access_level([], "restricted", [uuid.uuid4()]) == "none"


def test_restricted_with_group_is_full() -> None:
    gid = uuid.uuid4()
    assert initiative_access_level([gid], "restricted", [gid]) == "full"


def test_public_filter_sql() -> None:
    clause = sql_public_initiative_filter()
    assert clause is not None


def test_private_filter_empty_groups_is_false() -> None:
    clause = sql_private_initiative_filter([])
    # Sans groupes, le filtre privé doit être FALSE (aucune fuite)
    compiled = str(clause.compile(compile_kwargs={"literal_binds": True}))
    assert "false" in compiled.lower()


def test_visible_filter_hides_restricted_without_group() -> None:
    clause = sql_visible_initiative_filter([])
    compiled = str(clause.compile(compile_kwargs={"literal_binds": True}))
    assert "restricted" not in compiled.lower()


def test_urgency_normal_always_allowed(runtime_config_dev: RuntimeConfig) -> None:
    result = check_urgency_permission(
        runtime_config_dev,
        requester_role="intern",
        requester_level=1,
        target_level=5,
        urgency_level="normal",
    )
    assert result.allowed is True


def test_urgency_intern_cannot_send_high(runtime_config_dev: RuntimeConfig) -> None:
    result = check_urgency_permission(
        runtime_config_dev,
        requester_role="intern",
        requester_level=1,
        target_level=2,
        urgency_level="high",
    )
    assert result.allowed is False


def test_urgency_hierarchy_delta_blocked(runtime_config_dev: RuntimeConfig) -> None:
    result = check_urgency_permission(
        runtime_config_dev,
        requester_role="employee",
        requester_level=1,
        target_level=5,  # delta +4 > max 2 pour employee
        urgency_level="high",
    )
    assert result.allowed is False
    assert "hiérarchique" in (result.reason or "")


def test_urgency_critical_requires_reason(runtime_config_dev: RuntimeConfig) -> None:
    result = check_urgency_permission(
        runtime_config_dev,
        requester_role="expert",
        requester_level=3,
        target_level=4,
        urgency_level="critical",
        urgency_reason=None,
        require_reason_check=True,
    )
    assert result.allowed is False
    assert "justification" in (result.reason or "")
