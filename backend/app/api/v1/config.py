"""Exposition du sous-ensemble public non sensible de `runtime.yaml` pour le Frontend."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.config_build import BuildConfig
from app.core.config_runtime import (
    InitiativeStatus,
    MessagingChannel,
    RuntimeConfig,
    UrgencyLevel,
    UserRole,
    VisibilityLevel,
)
from app.core.deps import get_build_config, get_runtime_config

router = APIRouter(prefix="/config", tags=["config"])


class PublicSourceWeightsOut(BaseModel):
    initiatives: float
    skills: float
    job_description: float


class PublicRuntimeConfigOut(BaseModel):
    app_title: str
    app_version: str
    embedding_provider: str
    embedding_dimension: int
    organization_name: str
    default_locale: str
    auth_mode: str
    allowed_visibility_levels: list[VisibilityLevel]
    manager_validation_required: bool
    require_archive_reason: bool
    duplicate_threshold: float
    synergy_threshold: float
    status_labels: dict[InitiativeStatus, str]
    critical_friend_enabled: bool
    default_weekly_quota: int
    high_load_badge_ratio: float
    focus_default_duration_days: int
    focus_cooldown_days: int
    focus_max_duration_days_by_role: dict[UserRole, int]
    urgency_enabled: bool
    urgency_levels: list[UrgencyLevel]
    require_reason_for_critical: bool
    default_temporary_question_ttl_days: int
    enabled_messaging_channels: list[MessagingChannel]
    default_messaging_channel: MessagingChannel
    solicitation_nominative_ttl_days: int
    scoring_source_weights: PublicSourceWeightsOut


@router.get("/public", response_model=PublicRuntimeConfigOut)
async def get_public_config(
    build_cfg: BuildConfig = Depends(get_build_config),
    runtime_cfg: RuntimeConfig = Depends(get_runtime_config),
) -> PublicRuntimeConfigOut:
    return PublicRuntimeConfigOut(
        app_title=build_cfg.branding.default_app_title,
        app_version=build_cfg.app.version,
        embedding_provider=build_cfg.embedding.provider,
        embedding_dimension=build_cfg.embedding.dimension,
        organization_name=runtime_cfg.organization.name,
        default_locale=runtime_cfg.organization.default_locale,
        auth_mode=runtime_cfg.auth.mode,
        allowed_visibility_levels=runtime_cfg.organization.allowed_visibility_levels,
        manager_validation_required=runtime_cfg.initiatives.manager_validation_required,
        require_archive_reason=runtime_cfg.initiatives.require_archive_reason,
        duplicate_threshold=runtime_cfg.initiatives.duplicate_threshold,
        synergy_threshold=runtime_cfg.initiatives.synergy_threshold,
        status_labels=runtime_cfg.initiatives.status_labels,
        critical_friend_enabled=runtime_cfg.initiatives.critical_friend.enabled,
        default_weekly_quota=runtime_cfg.shield_fairness.default_weekly_quota,
        high_load_badge_ratio=runtime_cfg.shield_fairness.high_load_badge_ratio,
        focus_default_duration_days=runtime_cfg.shield_fairness.focus_mode.default_duration_days,
        focus_cooldown_days=runtime_cfg.shield_fairness.focus_mode.cooldown_days_between_focus,
        focus_max_duration_days_by_role=runtime_cfg.shield_fairness.focus_mode.max_duration_days_by_role,
        urgency_enabled=runtime_cfg.urgency.enabled,
        urgency_levels=runtime_cfg.urgency.levels,
        require_reason_for_critical=runtime_cfg.urgency.require_reason_for_critical,
        default_temporary_question_ttl_days=runtime_cfg.questions.default_temporary_ttl_days,
        enabled_messaging_channels=runtime_cfg.connectors.messaging.enabled_channels,
        default_messaging_channel=runtime_cfg.connectors.messaging.default_channel,
        solicitation_nominative_ttl_days=runtime_cfg.compliance.solicitation_nominative_ttl_days,
        scoring_source_weights=PublicSourceWeightsOut(
            initiatives=runtime_cfg.scoring.source_weights.initiatives,
            skills=runtime_cfg.scoring.source_weights.skills,
            job_description=runtime_cfg.scoring.source_weights.job_description,
        ),
    )
