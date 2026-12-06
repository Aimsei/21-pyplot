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

from app.core.config_runtime import ALL_ROLES, RuntimeConfig, UrgencyLevel, UserRole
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
from app.modules.questions_rerouting.models import Question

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


def question_is_visible(
    viewer_id: uuid.UUID,
    viewer_group_ids: Iterable[uuid.UUID],
    *,
    visibility: str,
    allowed_group_ids: Iterable[uuid.UUID],
    is_private_ephemeral: bool,
    author_id: uuid.UUID | None,
    final_referent_id: uuid.UUID | None,
) -> bool:
    """Vérifie l'accès effectif à une question (ACL de groupe + confidentialité éphémère)."""
    if visibility == "restricted":
        viewer_set = set(viewer_group_ids)
        allowed_set = set(allowed_group_ids)
        if not (viewer_set and allowed_set and (viewer_set & allowed_set)):
            return False
    elif visibility != "public":
        return False

    if is_private_ephemeral:
        return viewer_id in (author_id, final_referent_id)
    return True


def sql_visible_question_filter(
    viewer_id: uuid.UUID,
    viewer_group_ids: Sequence[uuid.UUID],
    *,
    for_similarity_search: bool = False,
) -> ColumnElement[bool]:
    """Prédicat SQL strict de pre-filtering ACL sur `questions`.

    En mode `for_similarity_search=True`, toute question `is_private_ephemeral=True`
    est systématiquement exclue (jamais retournée ni injectée dans `B_rerouting`).
    """
    if viewer_group_ids:
        group_array = literal(list(viewer_group_ids), type_=Question.allowed_group_ids.type)
        vis_pred: ColumnElement[bool] = or_(
            Question.visibility == "public",
            and_(
                Question.visibility == "restricted",
                Question.allowed_group_ids.op("&&")(group_array),
            ),
        )
    else:
        vis_pred = Question.visibility == "public"

    if for_similarity_search:
        priv_pred: ColumnElement[bool] = Question.is_private_ephemeral.is_(False)
    else:
        priv_pred = or_(
            Question.is_private_ephemeral.is_(False),
            Question.author_id == viewer_id,
            Question.final_referent_id == viewer_id,
        )
    return and_(vis_pred, priv_pred)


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


ROLE_HIERARCHY_RANK: dict[UserRole, int] = {
    "intern": 1,
    "employee": 2,
    "expert": 3,
    "manager": 4,
    "director": 5,
    "admin": 6,
}

OIDC_ALLOWED_ALGORITHMS: tuple[str, ...] = (
    "RS256",
    "RS384",
    "RS512",
    "ES256",
    "ES384",
    "ES512",
)


def parse_oidc_jwks(raw_json: str | None) -> list[dict[str, Any]] | None:
    """Parse et valide un JWKS local (JSON) pour mise en cache au démarrage."""
    if raw_json is None or not raw_json.strip():
        return None
    data = json.loads(raw_json)
    if not isinstance(data, dict):
        raise ValueError("OIDC_JWKS_JSON doit contenir un objet JSON avec une clé 'keys'.")
    keys = data.get("keys")
    if not isinstance(keys, list) or not all(isinstance(k, dict) for k in keys):
        raise ValueError("OIDC_JWKS_JSON['keys'] doit être une liste d'objets JWK.")
    return cast(list[dict[str, Any]], keys)


def _decode_oidc_token_offline(
    token: str,
    runtime_config: RuntimeConfig,
    env: EnvSettings,
    *,
    cached_jwks: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Valide un JWT OIDC exclusivement à partir du JWKS local (zéro appel réseau)."""
    keys: Sequence[dict[str, Any]] | None = cached_jwks
    if keys is None:
        if not env.oidc_jwks_json:
            raise UnauthorizedError(
                "OIDC_JWKS_JSON non configuré : validation hors-ligne impossible en mode air-gapped."
            )
        try:
            keys = parse_oidc_jwks(env.oidc_jwks_json)
        except Exception as exc:
            raise UnauthorizedError("JWKS local OIDC invalide.") from exc

    if not keys:
        raise UnauthorizedError("Aucune clé de signature disponible dans le JWKS local.")

    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if len(keys) > 1 and not kid:
            raise UnauthorizedError(
                "En-tête JWT 'kid' requis lorsque plusieurs clés JWKS sont configurées."
            )
        if kid is not None:
            matching = next((k for k in keys if k.get("kid") == kid), None)
        else:
            matching = keys[0]
        if matching is None:
            raise UnauthorizedError("Clé de signature OIDC introuvable dans le JWKS local.")
        jwk_obj = jwt.PyJWK.from_dict(matching)
        decoded = jwt.decode(
            token,
            key=jwk_obj.key,
            algorithms=list(OIDC_ALLOWED_ALGORITHMS),
            audience=runtime_config.auth.oidc.audience or runtime_config.auth.oidc.client_id,
            issuer=runtime_config.auth.oidc.issuer_url,
        )
        return decoded
    except UnauthorizedError:
        raise
    except Exception as exc:
        raise UnauthorizedError("Jeton OIDC invalide ou expiré.") from exc


def _extract_role_claim(claims: dict[str, Any], role_claim: str) -> UserRole | None:
    raw = claims.get(role_claim)
    if isinstance(raw, str):
        candidate = raw.strip().lower()
        if candidate in ALL_ROLES:
            return candidate
    elif isinstance(raw, list):
        valid = [
            cast(UserRole, str(item).strip().lower())
            for item in raw
            if str(item).strip().lower() in ALL_ROLES
        ]
        if valid:
            return max(valid, key=lambda r: ROLE_HIERARCHY_RANK[r])
    return None


async def resolve_current_user(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    env: EnvSettings,
    *,
    authorization_header: str | None,
    dev_user_id_header: str | None,
    dev_user_email_header: str | None,
    dev_user_cookie: str | None,
    cached_jwks: Sequence[dict[str, Any]] | None = None,
) -> AuthenticatedUser:
    """Résout l'utilisateur courant selon `auth.mode` (`dev_local` ou `oidc`)."""
    ctx = None
    token_group_codes: list[str] = []
    override_role: UserRole | None = None
    replace_groups_from_token = False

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
        claims = _decode_oidc_token_offline(token, runtime_config, env, cached_jwks=cached_jwks)
        oidc_cfg = runtime_config.auth.oidc
        sub = claims.get("sub")
        email = claims.get("email")
        normalized_email = str(email).lower().strip() if email else None
        override_role = _extract_role_claim(claims, oidc_cfg.role_claim)

        if sub:
            ctx = await repositories.fetch_user_with_context(session, sso_subject=str(sub))
        if ctx is None and normalized_email:
            ctx = await repositories.fetch_user_with_context(session, email=normalized_email)
        if ctx is None and oidc_cfg.auto_provision_users:
            if not sub or not normalized_email:
                raise UnauthorizedError(
                    "Claims OIDC 'sub' et 'email' requis pour l'auto-provisionnement."
                )
            initial_role: UserRole = override_role or "employee"
            raw_name = claims.get("name") or claims.get("preferred_username") or normalized_email
            created_user = await repositories.auto_provision_sso_user(
                session,
                sso_subject=str(sub),
                email=normalized_email,
                full_name=str(raw_name).strip()[:160],
                role=initial_role,
                hierarchy_level=ROLE_HIERARCHY_RANK[initial_role],
                default_weekly_quota=runtime_config.shield_fairness.default_weekly_quota,
            )
            if created_user is not None:
                ctx = await repositories.fetch_user_with_context(session, user_id=created_user.id)
        if ctx is None:
            raise UnauthorizedError("Compte SSO non provisionné dans la plateforme.")

        raw_groups = claims.get(oidc_cfg.groups_claim)
        if isinstance(raw_groups, list):
            token_group_codes = [str(g) for g in raw_groups if str(g).strip()]
        elif isinstance(raw_groups, str) and raw_groups.strip():
            token_group_codes = [raw_groups.strip()]
        replace_groups_from_token = oidc_cfg.groups_sync_mode == "authoritative"

    user, dept_name, job_title, groups = ctx
    if replace_groups_from_token:
        # Mode autoritaire (défaut prod/AD) : toute révocation AD est effective immédiatement.
        token_groups = await repositories.fetch_security_groups_by_codes(session, token_group_codes)
        group_map: dict[uuid.UUID, str] = {tg.id: tg.code for tg in token_groups}
    else:
        group_map = {g.id: g.code for g in groups}
        if token_group_codes:
            token_groups = await repositories.fetch_security_groups_by_codes(
                session, token_group_codes
            )
            for tg in token_groups:
                group_map[tg.id] = tg.code

    role = override_role if override_role is not None else cast(UserRole, user.role)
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
