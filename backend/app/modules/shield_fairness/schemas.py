"""Schémas Pydantic du domaine shield_fairness."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

AvailabilityStatus = Literal["available", "urgency_only", "focus"]


class AvailabilityUpdate(BaseModel):
    status: AvailabilityStatus
    focus_until: datetime | None = None
    weekly_quota: int | None = Field(default=None, ge=0)


class ShieldStatusOut(BaseModel):
    user_id: uuid.UUID
    availability: str
    weekly_quota: int
    sollicitations_last_7_days: int
    smoothing_multiplier: float
    badges: list[str] = Field(default_factory=list)
