"""
Schémas Pydantic pour identity_org.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DepartmentDTO(BaseModel):
    id: uuid.UUID
    name: str
    parent_id: uuid.UUID | None = None


class JobProfileDTO(BaseModel):
    id: uuid.UUID
    title: str
    description: str = ""
    department_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None


class JobProfileCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    department_id: uuid.UUID | None = None


class UserDTO(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    department_id: uuid.UUID | None = None
    job_profile_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    hierarchical_level: int
    is_active: bool


class HandoverSuggestion(BaseModel):
    """Suggestion de successeur pour le kit de passation."""

    user_id: uuid.UUID
    display_name: str
    match_score: float
    shared_skills: list[str] = Field(default_factory=list)
    shared_projects: list[str] = Field(default_factory=list)


class HandoverReport(BaseModel):
    """Rapport de passation agrégé."""

    departing_user_id: uuid.UUID
    projects_as_referent: list[str] = Field(default_factory=list)
    recurring_questions: list[str] = Field(default_factory=list)
    suggested_successors: list[HandoverSuggestion] = Field(default_factory=list)
    generated_at: datetime
