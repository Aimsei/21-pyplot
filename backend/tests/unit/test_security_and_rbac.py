"""Tests unitaires Plan A : durcissement sécurité, OIDC offline, RBAC et workflow initiatives."""

from __future__ import annotations

import json
import uuid
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import cast

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from app.core.config_build import BuildConfig
from app.core.config_runtime import RuntimeConfig, UserRole
from app.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.settings import EnvSettings
from app.main import create_app
from app.modules.auth_acl import repositories as auth_repos
from app.modules.auth_acl.models import SecurityGroup
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import (
    _decode_oidc_token_offline,
    _extract_role_claim,
    parse_oidc_jwks,
    require_roles,
    resolve_current_user,
)
from app.modules.identity_org.models import User
from app.modules.identity_org.services import assert_can_assign_privileges
from app.modules.initiatives.models import Initiative
from app.modules.initiatives.services import (
    _assert_initiative_readable,
    _project_initiative_out,
    assert_status_transition_allowed,
)


def _make_user(
    *,
    role: UserRole = "employee",
    hierarchy_level: int = 2,
    group_ids: list[uuid.UUID] | None = None,
    user_id: uuid.UUID | None = None,
) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id or uuid.uuid4(),
        email=f"{role}@demo.local",
        full_name=f"Test {role}",
        role=role,
        hierarchy_level=hierarchy_level,
        department_id=uuid.uuid4(),
        department_name="Cyber",
        job_title="Ingénieur",
        group_ids=group_ids or [],
        group_codes=[],
        is_manager_or_admin=role in ("manager", "director", "admin"),
        is_admin=role == "admin",
    )


def _make_oidc_runtime(runtime_config_dev: RuntimeConfig) -> RuntimeConfig:
    raw = deepcopy(runtime_config_dev.model_dump())
    raw["auth"]["mode"] = "oidc"
    raw["auth"]["dev_default_user_email"] = None
    raw["auth"]["oidc"]["issuer_url"] = "https://sso.internal.test/realms/apix"
    raw["auth"]["oidc"]["client_id"] = "apix-client"
    raw["auth"]["oidc"]["audience"] = "apix-client"
    return RuntimeConfig.model_validate(raw)


def test_create_app_blocks_dev_local_on_prod_and_airgapped(
    build_config_light: BuildConfig,
    runtime_config_dev: RuntimeConfig,
) -> None:
    for profile in ("prod", "airgapped"):
        raw_build = deepcopy(build_config_light.model_dump())
        raw_build["app"]["environment_profile"] = profile
        bcfg = BuildConfig.model_validate(raw_build)
        with pytest.raises(RuntimeError, match="dev_local"):
            create_app(build_config=bcfg, runtime_config=runtime_config_dev)


def test_parse_oidc_jwks_validation() -> None:
    assert parse_oidc_jwks(None) is None
    assert parse_oidc_jwks("   ") is None
    assert parse_oidc_jwks('{"keys": [{"kty": "RSA", "kid": "k1"}]}') == [
        {"kty": "RSA", "kid": "k1"}
    ]
    with pytest.raises(ValueError, match="objet JSON"):
        parse_oidc_jwks("[]")
    with pytest.raises(ValueError, match="liste"):
        parse_oidc_jwks('{"keys": "invalid"}')


def test_decode_oidc_supports_es256_rs256_and_requires_kid_when_multiple(
    runtime_config_dev: RuntimeConfig,
) -> None:
    oidc_cfg = _make_oidc_runtime(runtime_config_dev)
    now = datetime.now(UTC)
    payload = {
        "sub": "sso-user-1",
        "email": "marc.delacroix@demo.local",
        "iss": "https://sso.internal.test/realms/apix",
        "aud": "apix-client",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=10)).timestamp()),
        "groups": ["GRP_ALL"],
    }

    ec_priv = ec.generate_private_key(ec.SECP256R1())
    ec_jwk = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(ec_priv.public_key()))
    ec_jwk["kid"] = "ec-key-1"

    rsa_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rsa_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(rsa_priv.public_key()))
    rsa_jwk["kid"] = "rsa-key-1"

    env_empty = EnvSettings(oidc_jwks_json=None)
    single_jwks = [ec_jwk]
    multi_jwks = [ec_jwk, rsa_jwk]

    # Single ECDSA key: ES256 valide (avec ou sans kid) via cached_jwks
    tok_ec = jwt.encode(payload, ec_priv, algorithm="ES256", headers={"kid": "ec-key-1"})
    decoded_ec = _decode_oidc_token_offline(tok_ec, oidc_cfg, env_empty, cached_jwks=single_jwks)
    assert decoded_ec["sub"] == "sso-user-1"

    tok_ec_nokid = jwt.encode(payload, ec_priv, algorithm="ES256")
    assert (
        _decode_oidc_token_offline(tok_ec_nokid, oidc_cfg, env_empty, cached_jwks=single_jwks)[
            "sub"
        ]
        == "sso-user-1"
    )

    # Multi-clés JWKS : jeton SANS kid refusé !
    with pytest.raises(UnauthorizedError, match="kid"):
        _decode_oidc_token_offline(tok_ec_nokid, oidc_cfg, env_empty, cached_jwks=multi_jwks)

    # Multi-clés JWKS : kid RSA valide sélectionné
    tok_rsa = jwt.encode(payload, rsa_priv, algorithm="RS256", headers={"kid": "rsa-key-1"})
    decoded_rsa = _decode_oidc_token_offline(tok_rsa, oidc_cfg, env_empty, cached_jwks=multi_jwks)
    assert decoded_rsa["email"] == "marc.delacroix@demo.local"

    # kid inconnu refusé
    tok_bad_kid = jwt.encode(payload, ec_priv, algorithm="ES256", headers={"kid": "unknown"})
    with pytest.raises(UnauthorizedError, match="introuvable"):
        _decode_oidc_token_offline(tok_bad_kid, oidc_cfg, env_empty, cached_jwks=multi_jwks)

    # Absence totale de JWKS refusée
    with pytest.raises(UnauthorizedError, match="OIDC_JWKS_JSON"):
        _decode_oidc_token_offline(tok_ec, oidc_cfg, env_empty)


def test_extract_role_claim_handles_string_list_and_unknown() -> None:
    assert _extract_role_claim({"role": "manager"}, "role") == "manager"
    assert _extract_role_claim({"roles": ["employee", "expert", "bogus"]}, "roles") == "expert"
    assert _extract_role_claim({"role": "superroot"}, "role") is None
    assert _extract_role_claim({}, "role") is None


def test_rbac_assert_can_assign_privileges() -> None:
    grp_all = uuid.uuid4()
    grp_helios = uuid.uuid4()
    manager = _make_user(role="manager", hierarchy_level=4, group_ids=[grp_all])
    admin = _make_user(role="admin", hierarchy_level=6, group_ids=[grp_all])

    # Autorisé : manager crée un employee de niveau <= 4 avec ses propres groupes
    assert_can_assign_privileges(
        manager, new_role="employee", new_hierarchy_level=2, new_group_ids=[grp_all]
    )

    # Interdit : escalade vers admin ou director
    for forbidden_role in ("admin", "director"):
        with pytest.raises(ForbiddenError):
            assert_can_assign_privileges(manager, new_role=cast(UserRole, forbidden_role))

    # Interdit : niveau hiérarchique supérieur
    with pytest.raises(ForbiddenError):
        assert_can_assign_privileges(manager, new_hierarchy_level=5)

    # Interdit : groupe non détenu
    with pytest.raises(ForbiddenError):
        assert_can_assign_privileges(manager, new_group_ids=[grp_all, grp_helios])

    # Interdit : auto-modification des privilèges
    with pytest.raises(ForbiddenError):
        assert_can_assign_privileges(manager, target_user_id=manager.id, new_group_ids=[grp_all])

    # Interdit : modifier un admin ou director
    with pytest.raises(ForbiddenError):
        assert_can_assign_privileges(manager, existing_target_role="admin", new_role="employee")

    # Autorisé pour admin
    assert_can_assign_privileges(
        admin,
        target_user_id=uuid.uuid4(),
        existing_target_role="director",
        new_role="admin",
        new_hierarchy_level=6,
        new_group_ids=[grp_all, grp_helios],
    )


def test_initiative_status_transition_guards(runtime_config_dev: RuntimeConfig) -> None:
    employee = _make_user(role="employee")
    manager = _make_user(role="manager")

    for target in ("idea", "scoping", "in_progress", "deployed"):
        with pytest.raises(ForbiddenError):
            assert_status_transition_allowed(
                runtime_config_dev,
                employee,
                current_status="pending_validation",
                target_status=target,
            )

    # L'auteur peut archiver sa propre idée en attente
    assert_status_transition_allowed(
        runtime_config_dev,
        employee,
        current_status="pending_validation",
        target_status="archived",
    )

    # Un non-manager ne peut pas promouvoir une idée validée vers scoping/deployed
    for target in ("scoping", "in_progress", "deployed"):
        with pytest.raises(ForbiddenError):
            assert_status_transition_allowed(
                runtime_config_dev, employee, current_status="idea", target_status=target
            )

    # Réactivation d'une idée archivée bloquée si validation manager active
    with pytest.raises(ForbiddenError):
        assert_status_transition_allowed(
            runtime_config_dev, employee, current_status="archived", target_status="idea"
        )

    # Le manager peut tout faire
    assert_status_transition_allowed(
        runtime_config_dev,
        manager,
        current_status="pending_validation",
        target_status="deployed",
    )


def test_summary_only_projection_hides_group_codes_and_pending_visibility(
    runtime_config_dev: RuntimeConfig,
) -> None:
    grp_aether = uuid.uuid4()
    author_id = uuid.uuid4()
    other_user = _make_user(role="employee", group_ids=[])
    cleared_user = _make_user(role="employee", group_ids=[grp_aether])
    now = datetime.now(UTC)

    init = Initiative(
        id=uuid.uuid4(),
        title="Programme AETHER",
        public_summary="Résumé public",
        full_description="Détail secret ZIRCON-9",
        visibility="summary_only",
        allowed_group_ids=[grp_aether],
        status="in_progress",
        department_id=uuid.uuid4(),
        created_by=author_id,
        created_at=now,
        updated_at=now,
    )
    gmap = {grp_aether: "GRP_PROG_AETHER"}

    redacted = _project_initiative_out(
        runtime_config_dev, other_user, init, "Embed", "Thomas", None, gmap, [], []
    )
    assert redacted.is_summary_redacted is True
    assert redacted.full_description is None
    assert redacted.allowed_group_codes == []

    full = _project_initiative_out(
        runtime_config_dev, cleared_user, init, "Embed", "Thomas", None, gmap, [], []
    )
    assert full.is_summary_redacted is False
    assert full.full_description == "Détail secret ZIRCON-9"
    assert full.allowed_group_codes == ["GRP_PROG_AETHER"]

    # Initiative pending_validation invisible pour un autre non-manager (404)
    init.status = "pending_validation"
    with pytest.raises(NotFoundError):
        _assert_initiative_readable(other_user, init)
    author = _make_user(role="employee", user_id=author_id, group_ids=[])
    assert _assert_initiative_readable(author, init) == "summary"
    mgr = _make_user(role="manager", group_ids=[])
    assert _assert_initiative_readable(mgr, init) == "summary"


async def test_resolve_current_user_oidc_authoritative_vs_additive_and_role_claim(
    runtime_config_dev: RuntimeConfig,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ec_priv = ec.generate_private_key(ec.SECP256R1())
    ec_jwk = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(ec_priv.public_key()))
    ec_jwk["kid"] = "k-unit"

    grp_all = SecurityGroup(id=uuid.uuid4(), code="GRP_ALL", name="Tous")
    grp_helios = SecurityGroup(id=uuid.uuid4(), code="GRP_PROG_HELIOS", name="HELIOS")
    fake_user = User(
        id=uuid.uuid4(),
        sso_subject="sub-marc",
        email="marc.delacroix@demo.local",
        full_name="Marc Delacroix",
        role="expert",
        hierarchy_level=3,
        department_id=uuid.uuid4(),
        weekly_quota_max=5,
        availability_status="open",
        is_active=True,
    )

    async def _fake_fetch_user(_session: object, **_kwargs: object) -> object:
        return (fake_user, "Cyber", "Architecte", [grp_all, grp_helios])

    async def _fake_fetch_groups(_session: object, codes: list[str]) -> list[SecurityGroup]:
        by_code = {"GRP_ALL": grp_all, "GRP_PROG_HELIOS": grp_helios}
        return [by_code[c] for c in codes if c in by_code]

    monkeypatch.setattr(auth_repos, "fetch_user_with_context", _fake_fetch_user)
    monkeypatch.setattr(auth_repos, "fetch_security_groups_by_codes", _fake_fetch_groups)

    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "sub-marc",
            "email": "marc.delacroix@demo.local",
            "iss": "https://sso.internal.test/realms/apix",
            "aud": "apix-client",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=5)).timestamp()),
            "groups": ["GRP_ALL"],
            "role": "manager",
        },
        ec_priv,
        algorithm="ES256",
        headers={"kid": "k-unit"},
    )
    oidc_cfg = _make_oidc_runtime(runtime_config_dev)
    env = EnvSettings(oidc_jwks_json=None)

    # Mode authoritative (défaut) : GRP_PROG_HELIOS révoqué immédiatement !
    resolved = await resolve_current_user(
        cast(object, None),  # type: ignore[arg-type]
        oidc_cfg,
        env,
        authorization_header=f"Bearer {token}",
        dev_user_id_header=None,
        dev_user_email_header=None,
        dev_user_cookie=None,
        cached_jwks=[ec_jwk],
    )
    assert resolved.group_codes == ["GRP_ALL"]
    assert resolved.role == "manager"
    assert resolved.is_manager_or_admin is True
    require_roles(resolved, ("manager", "admin"))
    with pytest.raises(ForbiddenError):
        require_roles(resolved, ("admin",))

    # Mode additive : fusionne DB + jeton
    raw = deepcopy(oidc_cfg.model_dump())
    raw["auth"]["oidc"]["groups_sync_mode"] = "additive"
    additive_cfg = RuntimeConfig.model_validate(raw)
    resolved_add = await resolve_current_user(
        cast(object, None),  # type: ignore[arg-type]
        additive_cfg,
        env,
        authorization_header=f"Bearer {token}",
        dev_user_id_header=None,
        dev_user_email_header=None,
        dev_user_cookie=None,
        cached_jwks=[ec_jwk],
    )
    assert resolved_add.group_codes == ["GRP_ALL", "GRP_PROG_HELIOS"]

    # En-tête Bearer manquant -> 401
    with pytest.raises(UnauthorizedError):
        await resolve_current_user(
            cast(object, None),  # type: ignore[arg-type]
            oidc_cfg,
            env,
            authorization_header=None,
            dev_user_id_header=None,
            dev_user_email_header=None,
            dev_user_cookie=None,
            cached_jwks=[ec_jwk],
        )
