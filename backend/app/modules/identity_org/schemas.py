"""Schémas Pydantic du domaine identity_org."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.core.config_runtime import UserRole
from app.modules.shield_fairness.schemas import AvailabilityStatus, SmoothingBreakdown
from app.modules.skills_profile.schemas import UserSkillOut


class DepartmentOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    site_location: str | None = None
    parent_department_id: uuid.UUID | None = None


class SecurityGroupOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    description: str | None = None


class JobDescriptionOut(BaseModel):
    id: uuid.UUID
    department_id: uuid.UUID
    department_name: str
    title: str
    summary: str
    responsibilities: str
    updated_at: datetime


class JobDescriptionCreateIn(BaseModel):
    department_id: uuid.UUID
    title: str = Field(min_length=2, max_length=180)
    summary: str = Field(min_length=5, max_length=2000)
    responsibilities: str = Field(default="", max_length=4000)


class JobDescriptionUpdateIn(BaseModel):
    department_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=2, max_length=180)
    summary: str | None = Field(default=None, min_length=5, max_length=2000)
    responsibilities: str | None = Field(default=None, max_length=4000)


class UserDirectoryItem(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: UserRole
    hierarchy_level: int
    department_id: uuid.UUID
    department_name: str
    job_description_id: uuid.UUID | None = None
    job_title: str | None = None
    manager_id: uuid.UUID | None = None
    availability_status: AvailabilityStatus
    departure_date: date | None = None
    is_volunteer_reviewer: bool
    group_codes: list[str] = Field(default_factory=list)


class UserProfileOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: UserRole
    hierarchy_level: int
    department_id: uuid.UUID
    department_name: str
    job_title: str | None = None
    availability_status: AvailabilityStatus
    focus_until: datetime | None = None
    last_focus_ended_at: datetime | None = None
    focus_cooldown_until: datetime | None = None
    focus_cooldown_days: int = 0
    max_focus_days_for_role: int
    default_focus_days: int
    weekly_quota_max: int
    is_volunteer_reviewer: bool
    departure_date: date | None = None
    group_codes: list[str]
    shield: SmoothingBreakdown
    skills: list[UserSkillOut]


class OnboardUserIn(BaseModel):
    email: str = Field(min_length=5, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    full_name: str = Field(min_length=2, max_length=180)
    role: UserRole = "employee"
    hierarchy_level: int = Field(default=2, ge=1, le=6)
    department_id: uuid.UUID
    manager_id: uuid.UUID | None = None
    job_description_id: uuid.UUID | None = None
    group_ids: list[uuid.UUID] = Field(default_factory=list)
    weekly_quota_max: int | None = Field(default=None, ge=1, le=50)
    departure_date: date | None = None


class UserAssignmentUpdateIn(BaseModel):
    department_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    job_description_id: uuid.UUID | None = None
    role: UserRole | None = None
    hierarchy_level: int | None = Field(default=None, ge=1, le=6)
    departure_date: date | None = None
    clear_departure_date: bool = False
    group_ids: list[uuid.UUID] | None = None


class HandoverInitiativeItem(BaseModel):
    id: uuid.UUID
    title: str
    status: str
    visibility: str
    roles: list[str]


class HandoverQuestionItem(BaseModel):
    id: uuid.UUID
    question_text: str
    status: str
    usefulness_score: int
    has_resolution_notes: bool
    created_at: datetime


class HandoverSuccessorSuggestion(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    department_name: str
    job_title: str | None = None
    shared_skills: list[str]
    overlap_ratio: float
    same_department: bool


class HandoverKitOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    department_name: str
    job_title: str | None = None
    departure_date: date | None = None
    validated_skills: list[str]
    initiatives: list[HandoverInitiativeItem]
    recurring_questions: list[HandoverQuestionItem]
    suggested_successors: list[HandoverSuccessorSuggestion]
    generated_at: datetime
