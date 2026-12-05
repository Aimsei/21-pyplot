"""
Schémas Pydantic pour skills_profile.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.db.models import SkillValidationStatus


class SkillDTO(BaseModel):
    id: uuid.UUID
    name: str
    category: str = "general"
    synonyms: list[str] = Field(default_factory=list)


class SkillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    category: str = "general"
    synonyms: list[str] = Field(default_factory=list)


class UserSkillDTO(BaseModel):
    id: uuid.UUID
    skill_id: uuid.UUID
    skill_name: str
    validation_status: SkillValidationStatus
    validated_at: datetime | None = None


class ValidateSkillRequest(BaseModel):
    action: str = Field(..., pattern="^(validate|mask)$")
