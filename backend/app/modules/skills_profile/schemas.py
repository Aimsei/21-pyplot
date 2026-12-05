"""Schémas Pydantic du domaine skills_profile."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SkillOut(BaseModel):
    id: uuid.UUID
    name: str
    category: str
    synonyms: list[str] = Field(default_factory=list)


class UserSkillOut(BaseModel):
    skill: SkillOut
    proficiency_level: int
    validation_status: str
    last_practiced_at: datetime | None = None


class SkillClaimIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_name: str = Field(min_length=2, max_length=255)
    proficiency_level: int = Field(default=3, ge=1, le=5)


class SkillActionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: str = Field(pattern="^(validate|mask)$")
