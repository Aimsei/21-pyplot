"""Schémas Pydantic du domaine auth_acl (utilisateur authentifié, contexte ACL)."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AccessLevel = Literal["none", "summary", "full"]


class AuthenticatedUser(BaseModel):
    """Utilisateur résolu après authentification (dev_local ou OIDC)."""

    model_config = ConfigDict(frozen=True)

    id: uuid.UUID
    email: str
    full_name: str
    role: str
    hierarchy_level: int
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    job_title: str | None = None
    group_ids: list[uuid.UUID] = Field(default_factory=list)
    group_codes: list[str] = Field(default_factory=list)
    is_manager_or_admin: bool = False
    is_admin: bool = False


class DevUserOption(BaseModel):
    """Option d'utilisateur de démo (mode dev_local uniquement)."""

    id: uuid.UUID
    email: str
    full_name: str
    role: str
    hierarchy_level: int
    department_name: str | None = None
    job_title: str | None = None
    availability_status: str = "available"
    group_codes: list[str] = Field(default_factory=list)
    demo_hint: str = ""


class UrgencyCheckResult(BaseModel):
    allowed: bool
    level: str
    reason: str | None = None
