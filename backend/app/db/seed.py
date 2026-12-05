"""Seed de démo — données de démonstration pour le développement local."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.identity_org.models import Department, SecurityGroup, User, UserSecurityGroup


def _uid(label: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"expert-finder:{label}")


async def seed_database(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    rcfg: RuntimeConfig,
) -> dict[str, int]:
    """Injecte un jeu de démo idempotent (départements, groupes, utilisateurs)."""
    dept_cyber = Department(id=_uid("dept:CYBER"), code="CYBER", name="Cybersécurité")
    dept_prog = Department(id=_uid("dept:PROG"), code="PROG", name="Programmes")
    grp_all = SecurityGroup(id=_uid("grp:GRP_ALL"), code="GRP_ALL", name="Tous les salariés")
    grp_helios = SecurityGroup(
        id=_uid("grp:GRP_PROG_HELIOS"), code="GRP_PROG_HELIOS", name="Habilités HELIOS"
    )

    for obj in (dept_cyber, dept_prog, grp_all, grp_helios):
        session.add(obj)

    users = [
        User(
            id=_uid("user:claire"),
            sso_subject="dev:claire",
            email="claire.dubois@demo.local",
            full_name="Claire Dubois",
            role="employee",
            hierarchy_level=2,
            department_id=dept_prog.id,
        ),
        User(
            id=_uid("user:marc"),
            sso_subject="dev:marc",
            email="marc.delacroix@demo.local",
            full_name="Marc Delacroix",
            role="expert",
            hierarchy_level=3,
            department_id=dept_cyber.id,
        ),
        User(
            id=_uid("user:admin"),
            sso_subject="dev:admin",
            email="admin@demo.local",
            full_name="Camille Laurent",
            role="admin",
            hierarchy_level=5,
            department_id=dept_prog.id,
        ),
    ]
    for u in users:
        session.add(u)
    session.add(UserSecurityGroup(user_id=users[0].id, group_id=grp_all.id))
    session.add(UserSecurityGroup(user_id=users[1].id, group_id=grp_all.id))
    session.add(UserSecurityGroup(user_id=users[1].id, group_id=grp_helios.id))
    session.add(UserSecurityGroup(user_id=users[2].id, group_id=grp_all.id))

    await session.flush()
    return {"departments": 2, "groups": 2, "users": len(users)}
