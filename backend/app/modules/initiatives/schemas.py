"""Schémas Pydantic du domaine initiatives (projets, idées, doublons, esprit critique)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.config_runtime import InitiativeStatus, VisibilityLevel

MemberRole = Literal["initiator", "co_initiator", "lead", "contributor", "reviewer"]
MatchKind = Literal["duplicate", "synergy"]


class InitiativeMemberOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    department_name: str
    role: MemberRole
    joined_at: datetime


class InitiativeLinkOut(BaseModel):
    id: uuid.UUID
    source_initiative_id: uuid.UUID
    source_title: str
    target_initiative_id: uuid.UUID
    target_title: str
    link_type: str
    similarity_score: float | None = None
    notes: str | None = None
    created_at: datetime


class InitiativeOut(BaseModel):
    id: uuid.UUID
    title: str
    public_summary: str
    full_description: str | None = None
    is_summary_redacted: bool = False
    visibility: VisibilityLevel
    allowed_group_codes: list[str] = Field(default_factory=list)
    status: InitiativeStatus
    status_label: str
    archive_reason: str | None = None
    department_id: uuid.UUID
    department_name: str
    created_by: uuid.UUID
    created_by_name: str
    created_at: datetime
    validated_by_name: str | None = None
    validated_at: datetime | None = None
    validation_comment: str | None = None
    updated_at: datetime
    skills: list[str] = Field(default_factory=list)
    co_initiators: list[str] = Field(default_factory=list)


class InitiativeDetailOut(InitiativeOut):
    members: list[InitiativeMemberOut] = Field(default_factory=list)
    links: list[InitiativeLinkOut] = Field(default_factory=list)


class InitiativeCreateIn(BaseModel):
    title: str = Field(min_length=4, max_length=220)
    public_summary: str = Field(min_length=10, max_length=3000)
    full_description: str | None = Field(default=None, max_length=10000)
    visibility: VisibilityLevel = "public"
    allowed_group_ids: list[uuid.UUID] = Field(default_factory=list)
    status: Literal["idea", "scoping", "in_progress", "deployed"] = "idea"
    department_id: uuid.UUID | None = None
    skill_ids: list[uuid.UUID] = Field(default_factory=list)
    member_user_ids: list[uuid.UUID] = Field(default_factory=list)


class InitiativeUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=220)
    public_summary: str | None = Field(default=None, min_length=10, max_length=3000)
    full_description: str | None = Field(default=None, max_length=10000)
    status: InitiativeStatus | None = None
    archive_reason: str | None = Field(default=None, max_length=2000)
    visibility: VisibilityLevel | None = None
    allowed_group_ids: list[uuid.UUID] | None = None
    skill_ids: list[uuid.UUID] | None = None


class InitiativeDecisionIn(BaseModel):
    decision: Literal["approve_idea", "approve_scoping", "reject_archive"]
    comment: str | None = Field(default=None, max_length=2000)


class InitiativeMergeIn(BaseModel):
    target_initiative_id: uuid.UUID
    notes: str | None = Field(default=None, max_length=1000)


class SimilarityCheckIn(BaseModel):
    title: str = Field(default="", max_length=220)
    public_summary: str = Field(default="", max_length=3000)
    full_description: str | None = Field(default=None, max_length=5000)
    exclude_initiative_id: uuid.UUID | None = None


class SimilarityMatchOut(BaseModel):
    initiative_id: uuid.UUID
    title: str
    public_summary: str
    status: InitiativeStatus
    status_label: str
    archive_reason: str | None = None
    visibility: VisibilityLevel
    department_name: str
    created_by_name: str
    created_at: datetime
    similarity_score: float
    match_kind: MatchKind


class SimilarityCheckOut(BaseModel):
    duplicate_threshold: float
    synergy_threshold: float
    duplicates: list[SimilarityMatchOut]
    synergies: list[SimilarityMatchOut]


class CriticalFriendOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    department_name: str
    job_title: str | None = None
    complementary_skills: list[str]
    availability_status: str
    reason: str
