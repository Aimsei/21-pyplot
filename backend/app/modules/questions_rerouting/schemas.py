"""Schémas Pydantic du domaine questions_rerouting."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class QuestionCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_text: str = Field(min_length=5, max_length=5000)
    is_temporary: bool = True


class QuestionOut(BaseModel):
    id: uuid.UUID
    question_text: str
    status: str
    usefulness_score: int
    is_temporary: bool
    expires_at: datetime | None = None
    is_expired: bool
    created_at: datetime


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hop_id: uuid.UUID
    feedback: str = Field(pattern="^(positive|negative)$")
