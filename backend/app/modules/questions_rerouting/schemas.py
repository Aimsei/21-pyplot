"""
Schémas Pydantic pour questions_rerouting.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.db.models import QuestionStatus, ResolutionStatus


class QuestionCreate(BaseModel):
    content: str = Field(..., min_length=1)
    is_temporary: bool = True
    ttl_days: int | None = None


class QuestionDTO(BaseModel):
    id: uuid.UUID
    author_id: uuid.UUID
    content: str
    status: QuestionStatus
    expires_at: datetime | None = None
    utility_score: int
    created_at: datetime


class ReroutingHopDTO(BaseModel):
    id: uuid.UUID
    from_user_id: uuid.UUID
    to_user_id: uuid.UUID
    hop_order: int


class RerouteRequest(BaseModel):
    """Signalement 'Ce n'est pas le bon référent → Rediriger vers'."""

    question_id: uuid.UUID
    from_user_id: uuid.UUID
    to_user_id: uuid.UUID


class ResolutionCreate(BaseModel):
    status: ResolutionStatus
    free_text: str = ""
    links: list[str] = Field(default_factory=list)
    attachments: list[str] = Field(default_factory=list)


class ResolutionDTO(BaseModel):
    id: uuid.UUID
    question_id: uuid.UUID
    status: ResolutionStatus
    free_text: str
    links: list[str]
    created_at: datetime


class UsefulnessFeedback(BaseModel):
    """Retour binaire 'Utile' sur une question passée."""

    question_id: uuid.UUID
    useful: bool
