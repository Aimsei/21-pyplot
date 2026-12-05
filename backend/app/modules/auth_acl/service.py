"""
Service auth_acl — validation SSO, résolution des groupes, construction des filtres ACL.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_config
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.logging import get_logger
from app.core.security import decode_jwt
from app.db.models import ConfidentialityLevel, User
from app.modules.auth_acl.schemas import (
    AclContext,
    AclFilter,
    TokenPayload,
    UrgencyCheckRequest,
    UrgencyCheckResult,
)

logger = get_logger(__name__)


async def validate_sso_token(token: str) -> TokenPayload:
    """Valide un jeton SSO (OIDC) et extrait le payload utilisateur.

    En production, vérifie la signature auprès de l'issuer OIDC.
    """
    config = get_config()
    sso_config = config.identity["sso"]
    # En environnement réel : récupérer les JWKS de l'issuer et vérifier la signature
    # Ici : décodage avec vérification de l'issuer
    try:
        payload = decode_jwt(token, secret=sso_config.get("client_secret", ""))
    except Exception as exc:
        raise UnauthorizedError(f"Jeton SSO invalide: {exc}") from exc

    return TokenPayload(
        sub=str(payload.get("sub", "")),
        email=str(payload.get("email", "")),
        name=str(payload.get("name", "")),
        groups=list(payload.get("groups", [])),
        hierarchical_level=int(payload.get("hierarchical_level", 1)),
    )


async def resolve_user(db: AsyncSession, token_payload: TokenPayload) -> User:
    """Résout l'utilisateur en base depuis le payload SSO (JIT provisioning)."""
    result = await db.execute(select(User).where(User.sso_subject == token_payload.sub))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            sso_subject=token_payload.sub,
            email=token_payload.email,
            display_name=token_payload.name,
            hierarchical_level=token_payload.hierarchical_level,
        )
        db.add(user)
        await db.flush()
        logger.info("user_provisioned", user_id=str(user.id), email=user.email)
    return user


async def build_acl_context(db: AsyncSession, user: User, token_payload: TokenPayload) -> AclContext:
    """Construit le contexte ACL complet de l'utilisateur courant."""
    allowed_levels = ["public"]
    if "summary_viewers" in token_payload.groups:
        allowed_levels.append("summary_only")
    if "restricted_viewers" in token_payload.groups:
        allowed_levels.append("restricted")

    return AclContext(
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        department_id=user.department_id,
        hierarchical_level=user.hierarchical_level,
        groups=token_payload.groups,
        allowed_confidentiality=allowed_levels,
    )


def build_acl_filter(acl_context: AclContext) -> AclFilter:
    """Construit le filtre de pre-filtering obligatoire pour toute recherche.

    Garantit qu'un projet `restricted` non autorisé est INVISIBLE.
    """
    config = get_config()
    max_conf = "public"
    can_see_restricted = False
    if "restricted" in acl_context.allowed_confidentiality:
        max_conf = "restricted"
        can_see_restricted = True
    elif "summary_only" in acl_context.allowed_confidentiality:
        max_conf = "summary_only"

    # Matrice des droits d'urgence depuis la config runtime
    urgency_matrix = config.shield["urgency_matrix"]
    allowed_targets = [
        rule["to_level_max"]
        for rule in urgency_matrix
        if rule["from_level"] <= acl_context.hierarchical_level
    ]

    return AclFilter(
        max_confidentiality=max_conf,
        can_see_restricted=can_see_restricted,
        urgency_allowed_targets=allowed_targets,
    )


def check_urgency_rights(request: UrgencyCheckRequest) -> UrgencyCheckResult:
    """Vérifie qu'un demandeur peut déclencher une sollicitation urgente vers une cible."""
    config = get_config()
    matrix = config.shield["urgency_matrix"]
    for rule in matrix:
        if rule["from_level"] <= request.from_user_level and request.to_user_level <= rule["to_level_max"]:
            return UrgencyCheckResult(allowed=True, reason="Autorisé par la matrice des droits d'urgence")
    return UrgencyCheckResult(
        allowed=False,
        reason=f"Niveau {request.from_user_level} non autorisé à solliciter en urgence le niveau {request.to_user_level}",
    )


def apply_acl_to_project_query(acl_filter: AclFilter) -> dict[str, Any]:
    """Retourne les clauses WHERE à appliquer sur les projets selon l'ACL.

    Un projet restricted non autorisé ne doit JAMAIS apparaître, même par similarité.
    """
    if acl_filter.can_see_restricted:
        return {}  # Aucun filtre restrictif
    allowed = []
    if "public" in acl_filter.max_confidentiality or acl_filter.max_confidentiality in ("summary_only", "restricted"):
        allowed.append(ConfidentialityLevel.PUBLIC.value)
    if acl_filter.max_confidentiality in ("summary_only", "restricted"):
        allowed.append(ConfidentialityLevel.SUMMARY_ONLY.value)
    return {"confidentiality__in": allowed}
