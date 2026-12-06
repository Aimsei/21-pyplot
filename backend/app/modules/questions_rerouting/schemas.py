"""Schémas Pydantic du domaine questions_rerouting."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.config_runtime import MessagingChannel, UrgencyLevel
from app.modules.connectors.schemas import ContextualizedContact

QuestionStatus = Literal["open", "resolved", "unresolved", "unknown"]
QuestionVisibility = Literal["public", "restricted"]


class RerouteStepOut(BaseModel):
    id: uuid.UUID
    step_order: int
    from_user_id: uuid.UUID
    from_user_name: str
    to_user_id: uuid.UUID
    to_user_name: str
    redirected_by_name: str | None = None
    reason: str | None = None
    created_at: datetime


class QuestionCreateIn(BaseModel):
    question_text: str = Field(min_length=5, max_length=2000)
    target_user_id: uuid.UUID
    urgency_level: UrgencyLevel = "normal"
    urgency_reason: str | None = Field(default=None, max_length=500)
    channel: MessagingChannel = "copy"
    is_temporary: bool = False
    expires_at: datetime | None = None
    visibility: QuestionVisibility = "public"
    allowed_group_ids: list[uuid.UUID] = Field(default_factory=list)
    is_private_ephemeral: bool = False
    primary_skill_id: uuid.UUID | None = None


class QuestionVoteIn(BaseModel):
    is_useful: bool


class QuestionResolveIn(BaseModel):
    status: Literal["resolved", "unresolved", "unknown"]
    resolution_notes: str | None = Field(default=None, max_length=5000)
    resolution_links: list[str] = Field(default_factory=list, max_length=10)
    resolution_attachment_ref: str | None = Field(default=None, max_length=500)


class RerouteCreateIn(BaseModel):
    to_user_id: uuid.UUID
    reason: str | None = Field(default=None, max_length=1000)


class QuestionOut(BaseModel):
    id: uuid.UUID
    author_id: uuid.UUID | None
    author_name: str | None = None
    department_name: str | None = None
    question_text: str
    initial_referent_id: uuid.UUID | None
    initial_referent_name: str | None = None
    final_referent_id: uuid.UUID | None
    final_referent_name: str | None = None
    final_referent_email: str | None = None
    status: QuestionStatus
    resolution_notes: str | None = None
    resolution_links: list[str] = Field(default_factory=list)
    resolution_attachment_ref: str | None = None
    is_temporary: bool
    expires_at: datetime | None = None
    is_expired: bool
    visibility: QuestionVisibility = "public"
    allowed_group_codes: list[str] = Field(default_factory=list)
    is_private_ephemeral: bool = False
    usefulness_score: int
    my_vote: bool | None = None
    reroute_count: int = 0
    created_at: datetime
    updated_at: datetime


class QuestionDetailOut(QuestionOut):
    reroutes: list[RerouteStepOut] = Field(default_factory=list)
    contact: ContextualizedContact | None = None


class SimilarQuestionOut(BaseModel):
    id: uuid.UUID
    question_text: str
    status: QuestionStatus
    similarity_score: float
    vector_score: float
    lexical_score: float
    ranking_score: float
    usefulness_score: int
    my_vote: bool | None = None
    is_temporary: bool
    expires_at: datetime | None = None
    is_expired: bool
    visibility: QuestionVisibility = "public"
    allowed_group_codes: list[str] = Field(default_factory=list)
    is_private_ephemeral: bool = False
    validity_label: str
    resolution_notes: str | None = None
    resolution_links: list[str] = Field(default_factory=list)
    resolution_attachment_ref: str | None = None
    final_referent_id: uuid.UUID | None = None
    final_referent_name: str | None = None
    final_referent_job_title: str | None = None
    final_referent_department: str | None = None
    reroute_count: int = 0
    created_at: datetime
    contact: ContextualizedContact | None = None
