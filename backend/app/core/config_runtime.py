"""Schéma Pydantic v2 et chargeur de la configuration RUNTIME (`runtime.yaml`).

Pilote les 20 % sur-mesure propres à chaque organisation. Monté en lecture seule
dans le conteneur au démarrage ; toute erreur ou incohérence bloque le démarrage
(fail-fast) afin de garantir les invariants métier et RGPD/CSE.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

UserRole = Literal["intern", "employee", "expert", "manager", "director", "admin"]
VisibilityLevel = Literal["public", "summary_only", "restricted"]
UrgencyLevel = Literal["normal", "high", "critical"]
MessagingChannel = Literal["copy", "mailto", "teams", "slack", "mattermost", "tchap"]
InitiativeStatus = Literal[
    "idea", "pending_validation", "scoping", "in_progress", "deployed", "archived"
]

ALL_ROLES: tuple[UserRole, ...] = ("intern", "employee", "expert", "manager", "director", "admin")


def _default_visibility_levels() -> list[VisibilityLevel]:
    return ["public", "summary_only", "restricted"]


def _default_urgency_levels() -> list[UrgencyLevel]:
    return ["normal", "high", "critical"]


class OrganizationSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    default_locale: Literal["fr", "en"] = "fr"
    allowed_visibility_levels: list[VisibilityLevel] = Field(
        default_factory=_default_visibility_levels,
        min_length=1,
    )


class OidcSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issuer_url: str | None = None
    client_id: str | None = None
    audience: str | None = None
    groups_claim: str = "groups"
    role_claim: str = "role"
    auto_provision_users: bool = False


class AuthSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["dev_local", "oidc"] = "oidc"
    dev_default_user_email: str | None = None
    oidc: OidcSettings = Field(default_factory=OidcSettings)

    @model_validator(mode="after")
    def _validate_mode_requirements(self) -> AuthSettings:
        if self.mode == "oidc" and (not self.oidc.issuer_url or not self.oidc.client_id):
            raise ValueError("auth.oidc.issuer_url et auth.oidc.client_id sont requis en mode oidc")
        if self.mode == "dev_local" and not self.dev_default_user_email:
            raise ValueError("auth.dev_default_user_email est requis en mode dev_local")
        return self


class SmoothingCurveSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["inverse_power", "exponential"] = "inverse_power"
    min_multiplier: float = Field(default=0.25, gt=0.0, le=1.0)
    overload_steepness: float = Field(default=0.6, ge=0.0, le=5.0)
    urgent_only_multiplier: float = Field(default=0.40, gt=0.0, le=1.0)
    focus_multiplier: float = Field(default=0.15, gt=0.0, le=1.0)
    focus_urgent_multiplier: float = Field(default=0.35, gt=0.0, le=1.0)


class FocusModeSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_duration_days: int = Field(default=5, ge=1, le=30)
    max_duration_days_by_role: dict[UserRole, int]

    @model_validator(mode="after")
    def _validate_roles_and_caps(self) -> FocusModeSettings:
        missing = [role for role in ALL_ROLES if role not in self.max_duration_days_by_role]
        if missing:
            raise ValueError(f"max_duration_days_by_role incomplet, rôles manquants : {missing}")
        for role, days in self.max_duration_days_by_role.items():
            if not (1 <= days <= 60):
                raise ValueError(
                    f"Durée max Focus invalide pour {role}: {days} (attendu entre 1 et 60 jours)"
                )
        return self


class ShieldFairnessSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_weekly_quota: int = Field(default=5, ge=1, le=50)
    high_load_badge_ratio: float = Field(default=0.8, gt=0.0, le=2.0)
    smoothing_curve: SmoothingCurveSettings = Field(default_factory=SmoothingCurveSettings)
    focus_mode: FocusModeSettings


class UrgencyRoleRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allowed_levels: list[UrgencyLevel] = Field(min_length=1)
    max_target_hierarchy_delta: int = Field(ge=0, le=10)


class UrgencySettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    levels: list[UrgencyLevel] = Field(default_factory=_default_urgency_levels, min_length=1)
    require_reason_for_critical: bool = True
    role_rules: dict[UserRole, UrgencyRoleRule]

    @model_validator(mode="after")
    def _validate_role_rules(self) -> UrgencySettings:
        missing = [role for role in ALL_ROLES if role not in self.role_rules]
        if missing:
            raise ValueError(f"urgency.role_rules incomplet, rôles manquants : {missing}")
        return self


class CriticalFriendSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    max_suggestions: int = Field(default=3, ge=1, le=10)
    require_different_department: bool = True


class InitiativesSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    manager_validation_required: bool = True
    require_archive_reason: bool = True
    duplicate_threshold: float = Field(default=0.85, gt=0.0, le=1.0)
    synergy_threshold: float = Field(default=0.70, gt=0.0, le=1.0)
    include_archived_in_similarity: bool = True
    status_labels: dict[InitiativeStatus, str]
    critical_friend: CriticalFriendSettings = Field(default_factory=CriticalFriendSettings)

    @model_validator(mode="after")
    def _validate_thresholds(self) -> InitiativesSettings:
        if self.synergy_threshold >= self.duplicate_threshold:
            raise ValueError("synergy_threshold doit être strictement < duplicate_threshold")
        return self


class QuestionsSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_temporary_ttl_days: int = Field(default=30, ge=1, le=365)
    similarity_threshold: float = Field(default=0.35, ge=0.0, le=1.0)
    max_similar_questions: int = Field(default=5, ge=1, le=20)
    rerouting_similarity_threshold: float = Field(default=0.45, ge=0.0, le=1.0)
    rerouting_positive_bonus: float = Field(default=0.15, ge=0.0, le=1.0)
    rerouting_negative_penalty: float = Field(default=-0.12, ge=-1.0, le=0.0)
    rerouting_bonus_cap: float = Field(default=0.25, ge=0.0, le=1.0)
    rerouting_penalty_floor: float = Field(default=-0.20, ge=-1.0, le=0.0)
    usefulness_boost_weight: float = Field(default=0.05, ge=0.0, le=1.0)


class HybridWeights(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vector: float = Field(default=0.65, ge=0.0, le=1.0)
    lexical: float = Field(default=0.35, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_sum(self) -> HybridWeights:
        if abs((self.vector + self.lexical) - 1.0) > 1e-6:
            raise ValueError("scoring.hybrid_weights (vector + lexical) doit sommer à 1.0")
        return self


class SourceWeights(BaseModel):
    model_config = ConfigDict(extra="forbid")

    initiatives: float = Field(default=0.50, ge=0.0, le=1.0)
    skills: float = Field(default=0.35, ge=0.0, le=1.0)
    job_description: float = Field(default=0.15, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_sum(self) -> SourceWeights:
        total = self.initiatives + self.skills + self.job_description
        if abs(total - 1.0) > 1e-6:
            raise ValueError(
                "scoring.source_weights (initiatives + skills + job_description) doit sommer à 1.0"
            )
        return self


class FreshnessSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base: float = Field(default=0.50, ge=0.0, le=1.0)
    decay_weight: float = Field(default=0.50, ge=0.0, le=1.0)
    lambda_per_year: float = Field(default=0.35, ge=0.0, le=5.0)

    @model_validator(mode="after")
    def _validate_sum(self) -> FreshnessSettings:
        if abs((self.base + self.decay_weight) - 1.0) > 1e-6:
            raise ValueError("scoring.freshness (base + decay_weight) doit sommer à 1.0")
        return self


class HierarchyProtectionSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    generic_query_score_ceiling: float = Field(default=0.75, gt=0.0, le=1.0)
    penalty_per_level_above: float = Field(default=0.04, ge=0.0, le=0.25)


class ScoringSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hybrid_weights: HybridWeights = Field(default_factory=HybridWeights)
    source_weights: SourceWeights = Field(default_factory=SourceWeights)
    freshness: FreshnessSettings = Field(default_factory=FreshnessSettings)
    hierarchy_protection: HierarchyProtectionSettings = Field(
        default_factory=HierarchyProtectionSettings
    )
    max_expert_results: int = Field(default=10, ge=1, le=50)


class ComplianceSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    solicitation_nominative_ttl_days: int = Field(default=30, ge=1, le=365)
    purge_cron_hour_utc: int = Field(default=2, ge=0, le=23)
    enable_background_scheduler: bool = True
    # Invariant RGPD/CSE absolu : aucun classement individuel exposé au management
    expose_individual_rankings: Literal[False] = False


class MessagingConnectorSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled_channels: list[MessagingChannel] = Field(min_length=1)
    default_channel: MessagingChannel = "teams"
    mattermost_base_url: str | None = None
    tchap_base_url: str | None = None

    @model_validator(mode="after")
    def _validate_default(self) -> MessagingConnectorSettings:
        if self.default_channel not in self.enabled_channels:
            raise ValueError(
                "connectors.messaging.default_channel doit figurer dans enabled_channels"
            )
        return self


class InboundConnectorEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    schedule_cron: str = "0 3 * * *"


class InboundConnectorsSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ldap_ad: InboundConnectorEntry = Field(default_factory=InboundConnectorEntry)
    sirh: InboundConnectorEntry = Field(default_factory=InboundConnectorEntry)
    jira: InboundConnectorEntry = Field(default_factory=InboundConnectorEntry)
    gitlab: InboundConnectorEntry = Field(default_factory=InboundConnectorEntry)
    sharepoint: InboundConnectorEntry = Field(default_factory=InboundConnectorEntry)


class ConnectorsSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messaging: MessagingConnectorSettings
    inbound: InboundConnectorsSettings = Field(default_factory=InboundConnectorsSettings)


class RuntimeConfig(BaseModel):
    """Configuration organisationnelle complète montée en lecture seule au démarrage."""

    model_config = ConfigDict(extra="forbid")

    organization: OrganizationSettings
    auth: AuthSettings
    shield_fairness: ShieldFairnessSettings
    urgency: UrgencySettings
    initiatives: InitiativesSettings
    questions: QuestionsSettings = Field(default_factory=QuestionsSettings)
    scoring: ScoringSettings = Field(default_factory=ScoringSettings)
    compliance: ComplianceSettings = Field(default_factory=ComplianceSettings)
    connectors: ConnectorsSettings

    def content_hash(self) -> str:
        """Empreinte SHA-256 déterministe de la configuration validée (audit)."""
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def public_view(self) -> dict[str, object]:
        """Sous-ensemble non sensible exposé au frontend via endpoint dédié."""
        return {
            "organization": {
                "name": self.organization.name,
                "default_locale": self.organization.default_locale,
                "allowed_visibility_levels": self.organization.allowed_visibility_levels,
            },
            "auth": {"mode": self.auth.mode},
            "initiatives": {
                "manager_validation_required": self.initiatives.manager_validation_required,
                "status_labels": self.initiatives.status_labels,
            },
            "shield_fairness": {
                "default_weekly_quota": self.shield_fairness.default_weekly_quota,
                "high_load_badge_ratio": self.shield_fairness.high_load_badge_ratio,
            },
            "compliance": {
                "solicitation_nominative_ttl_days": (
                    self.compliance.solicitation_nominative_ttl_days
                ),
            },
            "connectors": {
                "messaging": {
                    "enabled_channels": self.connectors.messaging.enabled_channels,
                    "default_channel": self.connectors.messaging.default_channel,
                }
            },
        }


def load_runtime_config(path: Path) -> RuntimeConfig:
    """Charge et valide strictement le fichier YAML de configuration runtime."""
    if not path.exists():
        raise FileNotFoundError(
            f"Fichier de configuration RUNTIME introuvable : {path}. "
            "Montez-le en volume Docker sur /app/config/runtime.yaml:ro."
        )
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"Le fichier RUNTIME doit être un mapping YAML valide : {path}")
    return RuntimeConfig.model_validate(raw)
