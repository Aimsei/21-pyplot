"""Schémas Pydantic du domaine identity_org."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class DepartmentOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    site_location: str | None = None


class SecurityGroupOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str


class ReferenceDataOut(BaseModel):
    departments: list[DepartmentOut] = Field(default_factory=list)
    groups: list[SecurityGroupOut] = Field(default_factory=list)
