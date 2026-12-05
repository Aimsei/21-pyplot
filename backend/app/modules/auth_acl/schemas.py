"""Schémas Pydantic du domaine auth_acl."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel

from app.core.config_runtime import UrgencyLevel, UserRole

AccessLevel = Literal["none", "summary", "full"]


class SecurityGroupRef(BaseModel):
    id: uuid.UUID
    code: str
    name: str


class AuthenticatedUser(BaseModel):
    """Contexte de sécurité résolu pour chaque requête HTTP."""

    id: uuid.UUID
    email: str
    full_name: str
    role: UserRole
    hierarchy_level: int
    department_id: uuid.UUID
    department_name: str
    job_title: str | None = None
    group_ids: list[uuid.UUID]
    group_codes: list[str]
    is_manager_or_admin: bool
    is_admin: bool


class DevUserOption(BaseModel):
    """Profil de démonstration sélectionnable uniquement en mode `auth.mode == dev_local`."""

    id: uuid.UUID
    email: str
    full_name: str
    role: UserRole
    hierarchy_level: int
    department_name: str
    job_title: str | None = None
    availability_status: str
    group_codes: list[str]
    demo_hint: str


class DevSwitchIn(BaseModel):
    user_id: uuid.UUID


class UrgencyCheckResult(BaseModel):
    allowed: bool
    level: UrgencyLevel
    reason: str | None = None
