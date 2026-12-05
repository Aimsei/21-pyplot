"""Moteur d'authentification (dev_local / OIDC offline), pre-filtering ACL et matrice d'urgences.

Toute lecture ou recherche d'initiative DOIT utiliser les prédicats SQL construits ici
AVANT d'exécuter un tri vectoriel ou lexical.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterable, Sequence
from typing import Any, cast

import jwt
from sqlalchemy import ColumnElement, and_, false, or_
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.expression import literal

from app.core.config_runtime import RuntimeConfig, UrgencyLevel, UserRole
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.settings import EnvSettings
from app.modules.auth_acl import repositories
from app.modules.auth_acl.schemas import (
    AccessLevel,
    AuthenticatedUser,
    DevUserOption,
    UrgencyCheckResult,
)
from app.modules.initiatives.models import Initiative

_DEMO_HINTS: dict[str, str] = {
    "claire.dubois@demo.local": "Salariée non habilitée (test isolation ACL)",
    "lucas.martin@demo.local": "Stagiaire niv. 1 (test blocage urgence)",
    "nadia.benali@demo.local": "Experte sur-sollicitée (6/5 cette semaine)",
    "julien.mercier@demo.local": "Expert PKI/HSM #2 (remonte par lissage)",
    "marc.delacroix@demo.local": "Habilité HELIOS (projet restreint + PQC)",
    "thomas.leroy@demo.local": "Expert en mode Focus",
    "sophie.morel@demo.local": "Experte Urgences uniquement",
    "antoine.roux@demo.local": "Départ J+25 (Kit de passation)",
    "helene.garnier@demo.local": "Manager Cyber (validation idées, HELIOS)",
    "olivier.chevalier@demo.local": "Manager Embarqué (AETHER, passation)",
    "valerie.renaud@demo.local": "Manager Data (validation idées)",
    "philippe.moreau@demo.local": "Directeur Technique (toutes habilitations)",
    "ines.fontaine@demo.local": "Juridique / ITAR / RGPD (Esprit critique)",
    "admin@demo.local": "Administrateur (config active, purge RGPD)",
}


def initiative_access_level(
    viewer_group_ids: Iterable[uuid.UUID],
    visibility: str,
    allowed_group_ids: Iterable[uuid.UUID],
) -> AccessLevel:
    """Calcule le niveau d'accès effectif sur une initiative (`none`, `summary`, `full`)."""
    if visibility == "public":
        return "full"
    viewer_set = set(viewer_group_ids)
    allowed_set = set(allowed_group_ids)
    is_authorized = bool(viewer_set and allowed_set and (viewer_set & allowed_set))
    if visibility == "summary_only":
        return "full" if is_authorized else "summary"
    if visibility == "restricted":
        return "full" if is_authorized else "none"
    return "none"


def sql_public_initiative_filter() -> ColumnElement[bool]:
    """Prédicat de pre-filtering pour l'index PUBLIC (`public_embedding` / `public_tsv` uniquement)."""
    return Initiative.visibility.in_(["public", "summary_only"])


def sql_private_initiative_filter(
    viewer_group_ids: Sequence[uuid.UUID],
) -> ColumnElement[bool]:
    """Prédicat de pre-filtering strict pour l'index PRIVÉ (`private_embedding` / `private_tsv`).

    Retourne `FALSE` si l'utilisateur ne dispose d'aucun groupe d'habilitation.
    """
    if not viewer_group_ids:
        return false()
    group_array = literal(list(viewer_group_ids), type_=Initiative.allowed_group_ids.type)
    return and_(
        Initiative.visibility.in_(["summary_only", "restricted"]),
        Initiative.allowed_group_ids.op("&&")(group_array),
    )


def sql_visible_initiative_filter(
    viewer_group_ids: Sequence[uuid.UUID],
) -> ColumnElement[bool]:
    """Prédicat de liste d'initiatives visibles (zéro existence divulguée sur `restricted`)."""
    if not viewer_group_ids:
        return Initiative.visibility.in_(["public", "summary_only"])
    group_array = literal(list(viewer_group_ids), type_=Initiative.allowed_group_ids.type)
    return or_(
        Initiative.visibility.in_(["public", "summary_only"]),
        and_(
            Initiative.visibility == "restricted",
            Initiative.allowed_group_ids.op("&&")(group_array),
        ),
    )


def has_pg_uuid_overlap_param(viewer_group_ids: Sequence[uuid.UUID]) -> tuple[str, list[uuid.UUID]]:
    """Aide typée pour requêtes SQL explicites `allowed_group_ids && CAST(:gids AS uuid[])`."""
    _ = PG_UUID
    return "allowed_group_ids && CAST(:viewer_group_ids AS uuid[])", list(viewer_group_ids)


def check_urgency_permission(
    runtime_config: RuntimeConfig,
    *,
    requester_role: UserRole,
    requester_level: int,
    target_level: int,
    urgency_level: UrgencyLevel,
    urgency_reason: str | None = None,
    require_reason_check: bool = False,
) -> UrgencyCheckResult:
    """Évalue la matrice de droits d'urgence pilotée par `runtime.yaml`."""
    if urgency_level == "normal":
        return UrgencyCheckResult(allowed=True, level="normal")

    cfg = runtime_config.urgency
    if not cfg.enabled or urgency_level not in cfg.levels:
        return UrgencyCheckResult(
            allowed=False,
            level=urgency_level,
            reason="Les sollicitations urgentes sont désactivées par la configuration runtime.",
        )

    rule = cfg.role_rules.get(requester_role)
    if rule is None or urgency_level not in rule.allowed_levels:
        return UrgencyCheckResult(
            allowed=False,
            level=urgency_level,
            reason=(
                f"Votre rôle ({requester_role}) n'est pas autorisé à envoyer une sollicitation "
                f"de niveau « {urgency_level} »."
            ),
        )

    delta = target_level - requester_level
    if delta > rule.max_target_hierarchy_delta:
        return UrgencyCheckResult(
            allowed=False,
            level=urgency_level,
            reason=(
                f"Écart hiérarchique trop élevé (+{delta}, maximum autorisé : "
                f"+{rule.max_target_hierarchy_delta}) pour un envoi urgent direct. "
                "Passez par une demande normale ou votre manager."
            ),
        )

    if (
        require_reason_check
        and urgency_level == "critical"
        and cfg.require_reason_for_critical
        and not (urgency_reason and urgency_reason.strip())
    ):
        return UrgencyCheckResult(
            allowed=False,
            level=urgency_level,
            reason="Une justification est obligatoire pour une urgence critique.",
        )

    return UrgencyCheckResult(allowed=True, level=urgency_level)


def require_roles(user: AuthenticatedUser, allowed: Sequence[UserRole]) -> None:
    """Vérifie le rôle applicatif courant et lève 403 sinon."""
    if user.role not in allowed:
        raise ForbiddenError("Privilèges insuffisants pour accéder à cette ressource.")


def _decode_oidc_token_offline(
    token: str, runtime_config: RuntimeConfig, env: EnvSettings
) -> dict[str, Any]:
    """Valide un JWT OIDC exclusivement à partir du JWKS local (zéro appel réseau)."""
    if not env.oidc_jwks_json:
        raise UnauthorizedError(
            "OIDC_JWKS_JSON non configuré : validation hors-ligne impossible en mode air-gapped."
        )
    try:
        jwks_data = json.loads(env.oidc_jwks_json)
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        keys = jwks_data.get("keys", [])
        matching = next((k for k in keys if kid is None or k.get("kid") == kid), None)
        if matching is None:
            raise UnauthorizedError("Clé de signature OIDC introuvable dans le JWKS local.")
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(matching))
        decoded = jwt.decode(
            token,
            key=public_key,  # type: ignore[arg-type]
            algorithms=["RS256", "RS384", "RS512"],
            audience=runtime_config.auth.oidc.audience or runtime_config.auth.oidc.client_id,
            issuer=runtime_config.auth.oidc.issuer_url,
        )
        return decoded
    except UnauthorizedError:
        raise
    except Exception as exc:
        raise UnauthorizedError("Jeton OIDC invalide ou expiré.") from exc


async def resolve_current_user(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    env: EnvSettings,
    *,
    authorization_header: str | None,
    dev_user_id_header: str | None,
    dev_user_email_header: str | None,
    dev_user_cookie: str | None,
) -> AuthenticatedUser:
    """Résout l'utilisateur courant selon `auth.mode` (`dev_local` ou `oidc`)."""
    ctx = None
    extra_group_codes: list[str] = []

    if runtime_config.auth.mode == "dev_local":
        raw_id = dev_user_id_header or dev_user_cookie
        if raw_id:
            try:
                parsed_id = uuid.UUID(raw_id.strip())
            except ValueError as exc:
                raise UnauthorizedError("Identifiant utilisateur dev invalide.") from exc
            ctx = await repositories.fetch_user_with_context(session, user_id=parsed_id)
        elif dev_user_email_header:
            ctx = await repositories.fetch_user_with_context(
                session, email=dev_user_email_header.strip()
            )
        elif runtime_config.auth.dev_default_user_email:
            ctx = await repositories.fetch_user_with_context(
                session, email=runtime_config.auth.dev_default_user_email
            )
        if ctx is None:
            raise UnauthorizedError(
                "Utilisateur de démonstration introuvable. Exécutez le seed initial."
            )
    else:
        if not authorization_header or not authorization_header.lower().startswith("bearer "):
            raise UnauthorizedError("En-tête Authorization Bearer OIDC manquant.")
        token = authorization_header.split(" ", 1)[1].strip()
        claims = _decode_oidc_token_offline(token, runtime_config, env)
        sub = claims.get("sub")
        email = claims.get("email")
        if sub:
            ctx = await repositories.fetch_user_with_context(session, sso_subject=str(sub))
        if ctx is None and email:
            ctx = await repositories.fetch_user_with_context(session, email=str(email))
        if ctx is None:
            raise UnauthorizedError("Compte SSO non provisionné dans la plateforme.")
        raw_groups = claims.get(runtime_config.auth.oidc.groups_claim, [])
        if isinstance(raw_groups, list):
            extra_group_codes = [str(g) for g in raw_groups]

    user, dept_name, job_title, groups = ctx
    group_map = {g.id: g.code for g in groups}
    if extra_group_codes:
        token_groups = await repositories.fetch_security_groups_by_codes(session, extra_group_codes)
        for tg in token_groups:
            group_map[tg.id] = tg.code

    role = cast(UserRole, user.role)
    return AuthenticatedUser(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role,
        hierarchy_level=user.hierarchy_level,
        department_id=user.department_id,
        department_name=dept_name,
        job_title=job_title,
        group_ids=list(group_map.keys()),
        group_codes=sorted(group_map.values()),
        is_manager_or_admin=role in ("manager", "director", "admin"),
        is_admin=role == "admin",
    )


async def list_dev_users(
    session: AsyncSession, runtime_config: RuntimeConfig
) -> list[DevUserOption]:
    """Retourne les utilisateurs de démo uniquement si `auth.mode == dev_local`."""
    if runtime_config.auth.mode != "dev_local":
        raise ForbiddenError("Le sélecteur d'utilisateurs dev est désactivé en mode OIDC.")
    rows = await repositories.list_all_active_users_with_groups(session)
    return [
        DevUserOption(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            role=cast(UserRole, u.role),
            hierarchy_level=u.hierarchy_level,
            department_name=dept_name,
            job_title=job_title,
            availability_status=u.availability_status,
            group_codes=gcodes,
            demo_hint=_DEMO_HINTS.get(u.email, f"Rôle {u.role}"),
        )
        for u, dept_name, job_title, gcodes in rows
    ]
