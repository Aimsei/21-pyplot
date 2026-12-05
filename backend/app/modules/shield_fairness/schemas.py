"""Schémas Pydantic du domaine shield_fairness (lissage, Focus, sollicitations)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.config_runtime import MessagingChannel, UrgencyLevel
from app.modules.connectors.schemas import ContextualizedContact

AvailabilityStatus = Literal["open", "urgent_only", "focus"]


class SmoothingBreakdown(BaseModel):
    """Détail transparent du bouclier anti-sur-sollicitation pour un candidat."""

    load_7d: int
    weekly_quota_max: int
    load_ratio: float
    is_heavily_solicited: bool
    effective_availability: AvailabilityStatus
    focus_until: datetime | None = None
    load_multiplier: float
    availability_multiplier: float
    combined_multiplier: float
    badges: list[str]


class AvailabilityUpdateIn(BaseModel):
    availability_status: AvailabilityStatus
    focus_until: datetime | None = None
    weekly_quota_max: int = Field(ge=1, le=50)
    is_volunteer_reviewer: bool


class SolicitationCreateIn(BaseModel):
    question_id: uuid.UUID | None = None
    target_user_id: uuid.UUID
    question_text: str = Field(min_length=3, max_length=2000)
    urgency_level: UrgencyLevel = "normal"
    urgency_reason: str | None = Field(default=None, max_length=500)
    channel: MessagingChannel = "copy"
    primary_skill_id: uuid.UUID | None = None


class SolicitationOut(BaseModel):
    id: uuid.UUID
    question_id: uuid.UUID | None
    question_text: str | None = None
    question_status: str | None = None
    resolution_notes: str | None = None
    resolution_links: list[str] = Field(default_factory=list)
    resolution_attachment_ref: str | None = None
    requester_id: uuid.UUID | None
    requester_name: str | None = None
    target_user_id: uuid.UUID | None
    target_name: str | None = None
    target_department_name: str
    requester_department_name: str
    direction: Literal["sent", "received"]
    urgency_level: UrgencyLevel
    channel: MessagingChannel
    status: str
    was_useful: bool | None
    created_at: datetime
    contact: ContextualizedContact | None = None


class SolicitationFeedbackIn(BaseModel):
    was_useful: bool
