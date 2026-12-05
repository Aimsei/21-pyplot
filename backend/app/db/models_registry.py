"""Registre centralisant l'import de tous les modèles ORM pour Alembic."""

from __future__ import annotations

from app.db.base import Base
from app.modules.auth_acl.models import SecurityGroup, UserGroup
from app.modules.compliance_jobs.models import DepartmentFlowAggregate
from app.modules.identity_org.models import (
    Department,
    JobDescription,
    OrganizationConfigAudit,
    User,
)
from app.modules.initiatives.models import (
    Initiative,
    InitiativeLink,
    InitiativeMember,
    InitiativeSkill,
)
from app.modules.questions_rerouting.models import Question, QuestionReroute, QuestionVote
from app.modules.shield_fairness.models import Solicitation
from app.modules.skills_profile.models import Skill, UserSkill

__all__ = [
    "Base",
    "Department",
    "DepartmentFlowAggregate",
    "Initiative",
    "InitiativeLink",
    "InitiativeMember",
    "InitiativeSkill",
    "JobDescription",
    "OrganizationConfigAudit",
    "Question",
    "QuestionReroute",
    "QuestionVote",
    "SecurityGroup",
    "Skill",
    "Solicitation",
    "User",
    "UserGroup",
    "UserSkill",
]
