"""Schémas Pydantic du domaine initiatives."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class InitiativeCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=500)
    public_summary: str = Field(min_length=10, max_length=5000)
    full_description: str | None = None
    visibility: str = "public"
    department_id: uuid.UUID
    allowed_group_codes: list[str] = Field(default_factory=list)


class InitiativeOut(BaseModel):
    id: uuid.UUID
    title: str
    public_summary: str
    full_description: str | None
    is_summary_redacted: bool
    visibility: str
    status: str
    status_label: str
    department_name: str | None = None
    created_by_name: str | None = None
    created_at: datetime


class SimilarityMatchOut(BaseModel):
    initiative_id: uuid.UUID
    title: str
    similarity_score: float
    link_type: str  # duplicate | synergy


class SimilarityCheckOut(BaseModel):
    matches: list[SimilarityMatchOut] = Field(default_factory=list)
