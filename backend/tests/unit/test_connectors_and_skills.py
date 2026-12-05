"""Tests unitaires des fonctions pures : connecteurs (contact contextuel) et skills."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.core.config_runtime import RuntimeConfig
from app.modules.connectors.services import (
    build_contextualized_contact,
    get_inbound_connectors_status,
)
from app.modules.skills_profile.models import Skill, UserSkill
from app.modules.skills_profile.services import _to_user_skill_out


def test_build_contextualized_contact_teams(runtime_config_dev: RuntimeConfig) -> None:
    contact = build_contextualized_contact(
        runtime_config_dev,
        target_name="Marc Delacroix",
        target_email="marc.delacroix@demo.local",
        requester_name="Claire Dubois",
        question_text="Comment migrer vers ML-KEM ?",
        urgency_level="normal",
        proof_labels=["Expert PQC sur HELIOS"],
    )
    assert contact is not None
    assert "ML-KEM" in contact.subject
    assert "Marc" in contact.message  # prénom de la cible dans le message
    assert contact.links, "Au moins un lien de contact doit être proposé"
    assert contact.default_channel in ("teams", "mailto", "copy", "slack", "mattermost", "tchap")


def test_build_contextualized_contact_urgency_critical(runtime_config_dev: RuntimeConfig) -> None:
    contact = build_contextualized_contact(
        runtime_config_dev,
        target_name="Nadia Benali",
        target_email="nadia.benali@demo.local",
        requester_name="Claire Dubois",
        question_text="Incident critique PKI",
        urgency_level="critical",
        proof_labels=[],
    )
    assert contact is not None
    assert contact.subject  # sujet renseigné
    assert "Nadia" in contact.message  # prénom de la cible dans le message


def test_inbound_connectors_status(runtime_config_dev: RuntimeConfig) -> None:
    statuses = get_inbound_connectors_status(runtime_config_dev)
    names = {s.name for s in statuses}
    assert {"ldap_ad", "sirh", "jira", "gitlab", "sharepoint"} <= names
    for s in statuses:
        assert isinstance(s.enabled, bool)


def test_to_user_skill_out_projection() -> None:
    skill = Skill(
        id=uuid.uuid4(),
        name="Cryptographie post-quantique",
        slug="crypto-pqc",
        category="Cybersécurité",
        description="",
        synonyms=["PQC", "ML-KEM"],
    )
    us = UserSkill(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        skill_id=skill.id,
        proficiency_level=4,
        source="self_declared",
        is_validated_by_user=False,
        is_hidden_by_user=False,
        last_practiced_at=datetime.now(UTC),
    )
    out = _to_user_skill_out(us, skill)
    assert out.skill_name == "Cryptographie post-quantique"
    assert out.skill_slug == "crypto-pqc"
    assert out.proficiency_level == 4
    assert out.is_validated_by_user is False
    assert out.is_hidden_by_user is False
    assert "PQC" in out.synonyms
