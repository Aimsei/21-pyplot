"""
Service connectors — connecteurs entrants (AD/LDAP, SIRH, Jira, GitLab, SharePoint)
et sortants (deep links Teams, Slack, Mattermost, Tchap, email).
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from urllib.parse import quote

from app.core.config import get_config
from app.core.logging import get_logger

logger = get_logger(__name__)


class InboundConnector(ABC):
    """Interface standardisée pour les connecteurs entrants (passifs)."""

    @abstractmethod
    async def sync(self) -> dict[str, int]:
        """Synchronise les données depuis la source externe. Retourne des compteurs."""
        ...


class OutboundConnector(ABC):
    """Interface standardisée pour les connecteurs sortants (ponts de contact)."""

    @abstractmethod
    def build_deep_link(self, target_user: str, subject: str, body: str) -> str:
        """Génère un lien profond ou message pré-rempli vers l'outil de messagerie."""
        ...


# ============================================================
# Connecteurs entrants
# ============================================================

class LdapConnector(InboundConnector):
    """Synchronisation de l'annuaire AD/LDAP."""

    async def sync(self) -> dict[str, int]:
        config = get_config()
        ldap_url = config.identity["endpoints"].get("ldap_url", "")
        logger.info("ldap_sync_started", url=ldap_url)
        # En production : connexion LDAP réelle via python-ldap
        return {"users_synced": 0, "groups_synced": 0}


class SirhConnector(InboundConnector):
    """Synchronisation des fiches de poste depuis le SIRH."""

    async def sync(self) -> dict[str, int]:
        config = get_config()
        sirh_url = config.identity["endpoints"].get("sirh_api_url", "")
        logger.info("sirh_sync_started", url=sirh_url)
        return {"job_profiles_synced": 0}


class JiraConnector(InboundConnector):
    """Détection passive des projets/compétences depuis Jira."""

    async def sync(self) -> dict[str, int]:
        logger.info("jira_sync_started")
        return {"projects_detected": 0, "skills_inferred": 0}


class GitLabConnector(InboundConnector):
    """Détection passive depuis GitLab."""

    async def sync(self) -> dict[str, int]:
        logger.info("gitlab_sync_started")
        return {"projects_detected": 0, "skills_inferred": 0}


# ============================================================
# Connecteurs sortants
# ============================================================

class TeamsConnector(OutboundConnector):
    def build_deep_link(self, target_user: str, subject: str, body: str) -> str:
        config = get_config()
        base = config.identity["messaging"].get("teams_webhook_base", "")
        return f"{base}&subject={quote(subject)}&body={quote(body)}&to={quote(target_user)}"


class SlackConnector(OutboundConnector):
    def build_deep_link(self, target_user: str, subject: str, body: str) -> str:
        return f"https://slack.com/app_redirect?channel={quote(target_user)}&message={quote(body)}"


class EmailConnector(OutboundConnector):
    def build_deep_link(self, target_user: str, subject: str, body: str) -> str:
        return f"mailto:{quote(target_user)}?subject={quote(subject)}&body={quote(body)}"


def get_outbound_connector(tool: str | None = None) -> OutboundConnector:
    """Factory — retourne le connecteur sortant selon la config runtime."""
    config = get_config()
    tool = tool or config.identity["messaging"]["default_tool"]
    connectors_map: dict[str, type[OutboundConnector]] = {
        "teams": TeamsConnector,
        "slack": SlackConnector,
        "email": EmailConnector,
    }
    cls = connectors_map.get(tool, EmailConnector)
    return cls()


def get_all_inbound_connectors() -> list[InboundConnector]:
    """Retourne tous les connecteurs entrants actifs selon la config build/runtime."""
    return [LdapConnector(), SirhConnector(), JiraConnector(), GitLabConnector()]
