"""
Schémas Pydantic pour search_matching.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """Requête de recherche d'expert en langage naturel."""

    query: str = Field(..., min_length=3)
    department_filter: uuid.UUID | None = None
    job_title_filter: str | None = None
    limit: int = Field(default=10, ge=1, le=50)


class SimilarQuestionResult(BaseModel):
    question_id: uuid.UUID
    content: str
    similarity_score: float
    utility_score: int
    created_at: datetime
    is_expired: bool
    referent_id: uuid.UUID | None = None
    has_resolution: bool = False


class ExpertMatchProof(BaseModel):
    """Preuve factuelle justifiant la recommandation (boîte blanche)."""

    type: str  # "project", "skill", "job_title", "rerouting", "freshness"
    label: str
    detail: str
    weight: float


class ExpertRecommendation(BaseModel):
    user_id: uuid.UUID
    display_name: str
    job_title: str = ""
    department: str = ""
    total_score: float
    proofs: list[ExpertMatchProof] = Field(default_factory=list)
    shield_badges: list[str] = Field(default_factory=list)
    smoothing_multiplier: float = 1.0
    contact_template: str = ""


class SearchResponse(BaseModel):
    similar_questions: list[SimilarQuestionResult] = Field(default_factory=list)
    expert_recommendations: list[ExpertRecommendation] = Field(default_factory=list)
    query_embedding_dim: int = 384
