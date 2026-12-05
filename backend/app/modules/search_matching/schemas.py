"""Schémas Pydantic du domaine search_matching (recherche hybride, recommandations)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.config_runtime import UrgencyLevel


class AskSearchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=3, max_length=2000)
    urgency_level: UrgencyLevel = "normal"
    urgency_reason: str | None = None
    department_id: uuid.UUID | None = None
    job_description_id: uuid.UUID | None = None
    include_expired_questions: bool = False


class MatchEvidence(BaseModel):
    source: Literal["initiative", "skill", "job_description", "rerouting"]
    label: str
    detail: str
    score: float
    vector_score: float | None = None
    lexical_score: float | None = None
    entity_id: uuid.UUID | None = None
    status: str | None = None
    visibility: str | None = None


class ScoreBreakdown(BaseModel):
    final_score: float
    hybrid_score: float
    initiatives_score: float
    skills_score: float
    job_description_score: float
    weighted_initiatives: float
    weighted_skills: float
    weighted_job_description: float
    rerouting_bonus: float
    freshness_factor: float
    smoothing_factor: float
    hierarchy_factor: float
    formula_summary: str


class ShieldInfo(BaseModel):
    combined_multiplier: float
    load_7d: int
    weekly_quota_max: int
    is_high_load: bool
    is_focus: bool
    is_urgency_only: bool
    labels: list[str] = Field(default_factory=list)


class ExpertRecommendationOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    hierarchy_level: int
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    job_title: str | None = None
    score: float
    breakdown: ScoreBreakdown
    shield: ShieldInfo
    urgency_allowed: bool
    evidence: list[MatchEvidence] = Field(default_factory=list)
    contact_href: str | None = None


class SimilarQuestionOut(BaseModel):
    id: uuid.UUID
    question_text: str
    status: str
    similarity_score: float
    vector_score: float
    lexical_score: float
    ranking_score: float
    usefulness_score: int
    is_temporary: bool
    expires_at: datetime | None = None
    is_expired: bool
    validity_label: str
    reroute_count: int = 0
    final_referent_name: str | None = None
    created_at: datetime


class AskSearchOut(BaseModel):
    query: str
    urgency_level: str
    similar_questions: list[SimilarQuestionOut] = Field(default_factory=list)
    experts: list[ExpertRecommendationOut] = Field(default_factory=list)
    embedding_model: str
    total_candidates_evaluated: int
