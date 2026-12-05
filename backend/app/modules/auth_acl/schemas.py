"""
Schémas Pydantic pour le module auth_acl.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TokenPayload(BaseModel):
    """Payload extrait du jeton SSO validé."""

    sub: str = Field(..., description="Subject SSO unique de l'utilisateur")
    email: str
    name: str
    groups: list[str] = Field(default_factory=list)
    hierarchical_level: int = Field(default=1, ge=1, le=5)


class AclContext(BaseModel):
    """Contexte ACL de l'utilisateur courant — résolu une fois par requête."""

    user_id: uuid.UUID
    email: str
    display_name: str
    department_id: uuid.UUID | None = None
    hierarchical_level: int = 1
    groups: list[str] = Field(default_factory=list)
    allowed_confidentiality: list[str] = Field(default_factory=list)


class AclFilter(BaseModel):
    """Filtre de pre-filtering à appliquer avant toute requête de recherche."""

    allowed_project_ids: list[uuid.UUID] | None = None  # None = tous les public/summary
    max_confidentiality: str = "public"
    can_see_restricted: bool = False
    urgency_allowed_targets: list[int] = Field(default_factory=list)


class UrgencyCheckRequest(BaseModel):
    from_user_level: int = Field(..., ge=1, le=5)
    to_user_level: int = Field(..., ge=1, le=5)


class UrgencyCheckResult(BaseModel):
    allowed: bool
    reason: str = ""
