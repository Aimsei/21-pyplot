"""
Tests d'isolation ACL — PRIORITÉ ABSOLUE.

Vérifie qu'un utilisateur sans habilitation ne peut ni lire, ni retrouver
par similarité sémantique, ni deviner l'existence d'un projet `restricted`.
"""

from __future__ import annotations

import uuid

import pytest

from app.core.config import RuntimeConfig
from app.modules.auth_acl.schemas import AclContext, AclFilter, UrgencyCheckRequest
from app.modules.auth_acl.service import (
    apply_acl_to_project_query,
    build_acl_filter,
    check_urgency_rights,
)


@pytest.fixture
def mock_config() -> RuntimeConfig:
    """Config runtime de test avec matrice d'urgence et niveaux de confidentialité."""
    raw = {
        "identity": {
            "sso": {"provider": "oidc"},
            "endpoints": {},
            "messaging": {"default_tool": "email"},
        },
        "governance": {
            "idea_publication_mode": "manager_validation",
            "confidentiality_levels_enabled": ["public", "summary_only", "restricted"],
            "archive_requires_reason": True,
        },
        "shield": {
            "default_weekly_quota": 10,
            "smoothing_curve": "linear",
            "smoothing_factor": 0.5,
            "focus_max_duration_days_by_role": {"default": 14, "manager": 7, "intern": 21},
            "urgency_matrix": [
                {"from_level": 1, "to_level_max": 5},
                {"from_level": 3, "to_level_max": 3},
                {"from_level": 5, "to_level_max": 1},
            ],
        },
        "compliance": {"retention_nominative_days": 30},
        "scoring_weights": {
            "project_relevance": 0.35,
            "skill_match": 0.30,
            "job_title_match": 0.15,
            "rerouting_history": 0.10,
            "freshness": 0.05,
        },
    }
    schema = {"type": "object"}  # Schéma minimal pour les tests
    return RuntimeConfig(raw=raw, schema=schema)


class TestAclIsolation:
    """Vérifie la non-fuite d'existence des projets restricted."""

    def test_public_user_cannot_see_restricted(self, mock_config: RuntimeConfig) -> None:
        """Un utilisateur sans groupe restricted ne doit pas voir les projets restricted."""
        acl_context = AclContext(
            user_id=uuid.uuid4(),
            email="user@example.com",
            display_name="User",
            hierarchical_level=1,
            groups=[],
            allowed_confidentiality=["public"],
        )
        acl_filter = build_acl_filter(acl_context)
        assert acl_filter.max_confidentiality == "public"
        assert acl_filter.can_see_restricted is False

    def test_restricted_user_can_see_all(self, mock_config: RuntimeConfig) -> None:
        """Un utilisateur avec le groupe restricted voit tous les niveaux."""
        acl_context = AclContext(
            user_id=uuid.uuid4(),
            email="admin@example.com",
            display_name="Admin",
            hierarchical_level=5,
            groups=["restricted_viewers"],
            allowed_confidentiality=["public", "summary_only", "restricted"],
        )
        acl_filter = build_acl_filter(acl_context)
        assert acl_filter.can_see_restricted is True
        assert acl_filter.max_confidentiality == "restricted"

    def test_summary_user_sees_public_and_summary(self, mock_config: RuntimeConfig) -> None:
        """Un utilisateur summary_only voit public + summary_only, pas restricted."""
        acl_context = AclContext(
            user_id=uuid.uuid4(),
            email="summary@example.com",
            display_name="Summary User",
            hierarchical_level=2,
            groups=["summary_viewers"],
            allowed_confidentiality=["public", "summary_only"],
        )
        acl_filter = build_acl_filter(acl_context)
        assert acl_filter.max_confidentiality == "summary_only"
        assert acl_filter.can_see_restricted is False

    def test_acl_filter_excludes_restricted_from_query(self, mock_config: RuntimeConfig) -> None:
        """Le filtre ACL doit exclure restricted des résultats de recherche."""
        acl_context = AclContext(
            user_id=uuid.uuid4(),
            email="user@example.com",
            display_name="User",
            hierarchical_level=1,
            groups=[],
            allowed_confidentiality=["public"],
        )
        acl_filter = build_acl_filter(acl_context)
        query_constraints = apply_acl_to_project_query(acl_filter)
        assert "confidentiality__in" in query_constraints
        assert "restricted" not in query_constraints["confidentiality__in"]

    def test_restricted_project_invisible_to_public_user(self, mock_config: RuntimeConfig) -> None:
        """Test d'intégration : un projet restricted n'apparaît jamais pour un user public."""
        acl_context = AclContext(
            user_id=uuid.uuid4(),
            email="user@example.com",
            display_name="User",
            hierarchical_level=1,
            groups=[],
            allowed_confidentiality=["public"],
        )
        acl_filter = build_acl_filter(acl_context)
        constraints = apply_acl_to_project_query(acl_filter)
        allowed_levels = constraints.get("confidentiality__in", [])
        assert "restricted" not in allowed_levels, (
            "FUITE DE SÉCURITÉ : un projet restricted serait visible"
        )


class TestUrgencyMatrix:
    """Vérifie la matrice des droits d'envoi d'urgences."""

    def test_level_5_can_urgent_level_1(self, mock_config: RuntimeConfig) -> None:
        result = check_urgency_rights(UrgencyCheckRequest(from_user_level=5, to_user_level=1))
        assert result.allowed is True

    def test_level_1_can_urgent_any_level(self, mock_config: RuntimeConfig) -> None:
        """Niveau 1 (stagiaire/ junior) peut urger jusqu'au niveau 5 selon la matrice."""
        result = check_urgency_rights(UrgencyCheckRequest(from_user_level=1, to_user_level=5))
        assert result.allowed is True

    def test_level_3_cannot_urgent_level_5(self, mock_config: RuntimeConfig) -> None:
        """Niveau 3 ne peut urger que jusqu'au niveau 3."""
        result = check_urgency_rights(UrgencyCheckRequest(from_user_level=3, to_user_level=5))
        assert result.allowed is False

    def test_level_2_cannot_urgent_level_4(self, mock_config: RuntimeConfig) -> None:
        """Niveau 2 n'est pas dans la matrice pour le niveau 4."""
        result = check_urgency_rights(UrgencyCheckRequest(from_user_level=2, to_user_level=4))
        assert result.allowed is False
