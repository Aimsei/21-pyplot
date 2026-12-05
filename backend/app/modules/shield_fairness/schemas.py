"""
Schémas Pydantic pour shield_fairness.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.db.models import AvailabilityStatus


class AvailabilityUpdate(BaseModel):
    status: AvailabilityStatus
    focus_until: datetime | None = None
    weekly_quota: int | None = Field(default=None, ge=0)


class ShieldStatusDTO(BaseModel):
    user_id: uuid.UUID
    availability: AvailabilityStatus
    weekly_quota: int
    sollicitations_last_7_days: int
    smoothing_multiplier: float
    badges: list[str] = Field(default_factory=list)


class SolicitationRecord(BaseModel):
    from_user_id: uuid.UUID
    to_user_id: uuid.UUID
    is_urgent: bool = False
    question_id: uuid.UUID | None = None
