"""Schémas Pydantic du moteur de recherche hybride boîte blanche (`search_matching`)."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.core.config_runtime import UrgencyLevel, UserRole
from app.modules.auth_acl.schemas import UrgencyCheckResult
from app.modules.connectors.schemas import ContextualizedContact
from app.modules.questions_rerouting.schemas import SimilarQuestionOut
from app.modules.shield_fairness.schemas import SmoothingBreakdown

EvidenceSource = Literal["initiative", "skill", "job_description", "rerouting"]


class AskSearchIn(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    department_id: uuid.UUID | None = None
    job_description_id: uuid.UUID | None = None
    urgency_level: UrgencyLevel = "normal"
    include_expired_questions: bool = True


class MatchEvidence(BaseModel):
    """Preuve factuelle autorisée justifiant la recommandation d'un expert."""

    source: EvidenceSource
    label: str
    detail: str | None = None
    score: float
    vector_score: float | None = None
    lexical_score: float | None = None
    entity_id: uuid.UUID | None = None
    status: str | None = None
    visibility: str | None = None


class ScoreBreakdown(BaseModel):
    """Décomposition complète et déterministe de la formule boîte blanche."""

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


class ExpertRecommendationOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    role: UserRole
    hierarchy_level: int
    department_id: uuid.UUID
    department_name: str
    job_description_id: uuid.UUID | None = None
    job_title: str | None = None
    is_volunteer_reviewer: bool
    score: float
    breakdown: ScoreBreakdown
    shield: SmoothingBreakdown
    urgency_check: UrgencyCheckResult
    evidence: list[MatchEvidence]
    contact: ContextualizedContact


class AskSearchOut(BaseModel):
    query: str
    urgency_level: UrgencyLevel
    similar_questions: list[SimilarQuestionOut]
    experts: list[ExpertRecommendationOut]
    embedding_model: str
    total_candidates_evaluated: int
