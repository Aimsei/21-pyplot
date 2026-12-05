"""Schémas Pydantic du domaine skills_profile."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SkillSource = Literal["sirh", "connector_inferred", "self_declared"]


class SkillOut(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    category: str
    synonyms: list[str]
    description: str


class UserSkillOut(BaseModel):
    id: uuid.UUID
    skill_id: uuid.UUID
    skill_name: str
    skill_slug: str
    category: str
    synonyms: list[str]
    proficiency_level: int
    source: SkillSource
    is_validated_by_user: bool
    is_hidden_by_user: bool
    last_practiced_at: datetime


class UserSkillCreateIn(BaseModel):
    skill_id: uuid.UUID
    proficiency_level: int = Field(default=3, ge=1, le=5)


class UserSkillUpdateIn(BaseModel):
    is_validated_by_user: bool | None = None
    is_hidden_by_user: bool | None = None
    proficiency_level: int | None = Field(default=None, ge=1, le=5)
