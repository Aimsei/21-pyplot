"""
Tests unitaires des modules métier.
"""

from __future__ import annotations

import pytest

from app.core.security import hash_content, generate_token


class TestCoreSecurity:
    def test_hash_content_is_deterministic(self) -> None:
        h1 = hash_content("test content")
        h2 = hash_content("test content")
        assert h1 == h2
        assert len(h1) == 64  # SHA-256 hex

    def test_hash_content_differs_for_different_input(self) -> None:
        assert hash_content("a") != hash_content("b")

    def test_generate_token_is_unique(self) -> None:
        t1 = generate_token()
        t2 = generate_token()
        assert t1 != t2
        assert len(t1) >= 32


class TestConfigValidation:
    def test_public_view_excludes_sensitive_data(self) -> None:
        from app.core.config import RuntimeConfig
        raw = {
            "identity": {
                "sso": {"provider": "oidc", "oidc_issuer_url": "https://sso.example.com"},
                "endpoints": {"ldap_url": "ldaps://ldap.example.com"},
                "messaging": {"default_tool": "teams"},
            },
            "governance": {
                "idea_publication_mode": "open_base",
                "confidentiality_levels_enabled": ["public"],
                "archive_requires_reason": False,
            },
            "shield": {
                "default_weekly_quota": 10,
                "smoothing_curve": "linear",
                "focus_max_duration_days_by_role": {"default": 14},
                "urgency_matrix": [],
            },
            "compliance": {"retention_nominative_days": 30},
            "scoring_weights": {
                "project_relevance": 0.35, "skill_match": 0.30,
                "job_title_match": 0.15, "rerouting_history": 0.10, "freshness": 0.05,
            },
        }
        config = RuntimeConfig(raw=raw, schema={"type": "object"})
        public = config.public_view()
        # Ne doit PAS contenir les URLs internes, secrets, etc.
        assert "ldap_url" not in str(public)
        assert "oidc_issuer_url" not in str(public)
        assert public["messaging_default_tool"] == "teams"
