"""Services métiers du domaine initiatives (ACL, workflow, doublons)."""

from __future__ import annotations

import uuid
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import InitiativeStatus, RuntimeConfig, VisibilityLevel
from app.core.errors import ForbiddenError, NotFoundError
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import initiative_access_level
from app.modules.initiatives import repositories
from app.modules.initiatives.models import Initiative
from app.modules.initiatives.schemas import (
    InitiativeCreateIn,
    InitiativeOut,
    SimilarityCheckOut,
    SimilarityMatchOut,
)


def _status_label(rcfg: RuntimeConfig, status: str) -> str:
    return rcfg.initiatives.status_labels.get(cast(InitiativeStatus, status), status)


def project_initiative(
    rcfg: RuntimeConfig,
    viewer: AuthenticatedUser,
    init: Initiative,
    dept_name: str | None,
    creator_name: str | None,
) -> InitiativeOut:
    """Applique la projection ACL : 404 si `none`, full_description masquée si `summary`."""
    access = initiative_access_level(viewer.group_ids, init.visibility, init.allowed_group_ids)
    if access == "none":
        raise NotFoundError("Initiative introuvable.")
    redacted = access == "summary"
    return InitiativeOut(
        id=init.id, title=init.title, public_summary=init.public_summary,
        full_description=None if redacted else init.full_description,
        is_summary_redacted=redacted, visibility=cast(VisibilityLevel, init.visibility),
        status=cast(InitiativeStatus, init.status),
        status_label=_status_label(rcfg, init.status),
        department_name=dept_name, created_by_name=creator_name, created_at=init.created_at,
    )


async def list_initiatives(
    session: AsyncSession,
    rcfg: RuntimeConfig,
    viewer: AuthenticatedUser,
    *,
    status: str | None = None,
) -> list[InitiativeOut]:
    rows = await repositories.list_visible_initiatives(
        session, viewer.group_ids, status=status
    )
    return [project_initiative(rcfg, viewer, i, dn, un) for i, dn, un in rows]


async def get_initiative(
    session: AsyncSession,
    rcfg: RuntimeConfig,
    viewer: AuthenticatedUser,
    initiative_id: uuid.UUID,
) -> InitiativeOut:
    row = await repositories.get_initiative_by_id(session, initiative_id)
    if row is None:
        raise NotFoundError("Initiative introuvable.")
    init, dept_name, creator_name = row
    return project_initiative(rcfg, viewer, init, dept_name, creator_name)


async def create_initiative(
    session: AsyncSession,
    rcfg: RuntimeConfig,
    viewer: AuthenticatedUser,
    payload: InitiativeCreateIn,
) -> InitiativeOut:
    """Crée une initiative. Le statut initial dépend de manager_validation_required."""
    status = "pending_validation" if rcfg.initiatives.manager_validation_required else "idea"
    init = Initiative(
        title=payload.title,
        public_summary=payload.public_summary,
        full_description=payload.full_description,
        visibility=payload.visibility,
        status=status,
        department_id=payload.department_id,
        created_by=viewer.id,
    )
    session.add(init)
    await session.flush()
    await session.refresh(init)
    return project_initiative(rcfg, viewer, init, viewer.department_name, viewer.full_name)
