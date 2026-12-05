"""Registry central de tous les modèles SQLAlchemy (pour Alembic autogenerate).

Importer ce module enregistre tous les modèles sur `Base.metadata`.
"""

from __future__ import annotations

# Import side-effect : enregistre les tables sur Base.metadata
from app.modules.identity_org.models import (  # noqa: F401
    Department,
    JobProfile,
    SecurityGroup,
    User,
    UserSecurityGroup,
)
from app.modules.initiatives.models import (  # noqa: F401
    Initiative,
    InitiativeLink,
    InitiativeMember,
    InitiativeSkill,
)
from app.modules.questions_rerouting.models import (  # noqa: F401
    Question,
    ReroutingHop,
)
from app.modules.shield_fairness.models import Solicitation  # noqa: F401
from app.modules.skills_profile.models import Skill, UserSkill  # noqa: F401
