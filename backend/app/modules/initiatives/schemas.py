"""
Schémas Pydantic pour initiatives.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.db.models import ConfidentialityLevel, IdeaStatus


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: str = ""
    confidentiality: ConfidentialityLevel = ConfidentialityLevel.PUBLIC
    co_initiator_ids: list[uuid.UUID] = Field(default_factory=list)


class ProjectUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: IdeaStatus | None = None
    confidentiality: ConfidentialityLevel | None = None
    archive_reason: str | None = None


class ProjectDTO(BaseModel):
    id: uuid.UUID
    title: str
    description: str
    status: IdeaStatus
    confidentiality: ConfidentialityLevel
    archive_reason: str = ""
    created_at: datetime
    authors: list[dict[str, str]] = Field(default_factory=list)


class DuplicateCheckRequest(BaseModel):
    """Vérification anti-doublon en temps réel pendant la saisie."""

    text: str = Field(..., min_length=3)
    exclude_project_id: uuid.UUID | None = None


class DuplicateResult(BaseModel):
    project_id: uuid.UUID
    title: str
    similarity_score: float
    qualification: str  # "Doublon probable" ou "Synergie"


class CriticalSpiritRequest(BaseModel):
    """Sollicitation de profils 'Esprit critique' d'autres départements."""

    project_id: uuid.UUID
    required_skills: list[str] = Field(default_factory=list)
