"""Tests unitaires d'isolation ACL, séparation double vecteur et matrice d'urgences."""

from __future__ import annotations

import ast
import uuid
from pathlib import Path

from sqlalchemy.dialects import postgresql

from app.core.config_runtime import RuntimeConfig
from app.modules.auth_acl.services import (
    check_urgency_permission,
    initiative_access_level,
    question_is_visible,
    sql_private_initiative_filter,
    sql_public_initiative_filter,
    sql_visible_question_filter,
)

BACKEND_APP = Path(__file__).resolve().parents[2] / "app"


def test_initiative_access_levels() -> None:
    g_helios = uuid.uuid4()
    g_aether = uuid.uuid4()
    g_all = uuid.uuid4()

    # Public : toujours full même sans groupe
    assert initiative_access_level([], "public", []) == "full"
    assert initiative_access_level([g_all], "public", []) == "full"

    # summary_only : summary si non habilité, full si habilité
    assert initiative_access_level([], "summary_only", [g_aether]) == "summary"
    assert initiative_access_level([g_all], "summary_only", [g_aether]) == "summary"
    assert initiative_access_level([g_all, g_aether], "summary_only", [g_aether]) == "full"

    # restricted : none si non habilité, full si habilité
    assert initiative_access_level([], "restricted", [g_helios]) == "none"
    assert initiative_access_level([g_all, g_aether], "restricted", [g_helios]) == "none"
    assert initiative_access_level([g_all, g_helios], "restricted", [g_helios]) == "full"


def test_sql_private_filter_is_false_without_groups() -> None:
    expr = sql_private_initiative_filter([])
    compiled = str(expr.compile(dialect=postgresql.dialect()))
    assert compiled.lower() == "false"


def test_sql_private_filter_uses_array_overlap() -> None:
    gid = uuid.uuid4()
    expr = sql_private_initiative_filter([gid])
    compiled = str(expr.compile(dialect=postgresql.dialect()))
    assert "&&" in compiled
    assert "allowed_group_ids" in compiled


def test_sql_public_filter_never_includes_restricted() -> None:
    expr = sql_public_initiative_filter()
    compiled = str(
        expr.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    )
    assert "restricted" not in compiled
    assert "public" in compiled
    assert "summary_only" in compiled


def test_no_repository_function_queries_both_embedding_columns() -> None:
    """Invariant backend/AGENTS.md : jamais public_embedding et private_embedding ensemble."""
    repo_files = list(BACKEND_APP.glob("modules/*/repositories.py"))
    assert repo_files, "Aucun repository trouvé"
    for rfile in repo_files:
        tree = ast.parse(rfile.read_text(encoding="utf-8"), filename=str(rfile))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Ignore le docstring, inspecte tous les attributs et chaînes SQL du corps
                body_nodes = node.body
                if (
                    body_nodes
                    and isinstance(body_nodes[0], ast.Expr)
                    and isinstance(body_nodes[0].value, ast.Constant)
                    and isinstance(body_nodes[0].value.value, str)
                ):
                    body_nodes = body_nodes[1:]
                refs: set[str] = set()
                for stmt in body_nodes:
                    for sub in ast.walk(stmt):
                        if isinstance(sub, ast.Attribute) and sub.attr in (
                            "public_embedding",
                            "private_embedding",
                        ):
                            refs.add(sub.attr)
                        elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                            if "public_embedding" in sub.value:
                                refs.add("public_embedding")
                            if "private_embedding" in sub.value:
                                refs.add("private_embedding")
                assert len(refs) < 2, (
                    f"Violation invariant vectoriel dans {rfile.name}:{node.name} : "
                    "public_embedding et private_embedding dans la même fonction SQL"
                )


def test_urgency_matrix_blocks_intern_to_director(runtime_config_dev: RuntimeConfig) -> None:
    # Stagiaire (niv 1) -> Directeur (niv 5) : normal autorisé, high/critical bloqués
    assert (
        check_urgency_permission(
            runtime_config_dev,
            requester_role="intern",
            requester_level=1,
            target_level=5,
            urgency_level="normal",
        ).allowed
        is True
    )

    res_high = check_urgency_permission(
        runtime_config_dev,
        requester_role="intern",
        requester_level=1,
        target_level=5,
        urgency_level="high",
    )
    assert res_high.allowed is False
    assert res_high.reason is not None

    res_crit = check_urgency_permission(
        runtime_config_dev,
        requester_role="intern",
        requester_level=1,
        target_level=2,
        urgency_level="critical",
    )
    assert res_crit.allowed is False


def test_urgency_matrix_requires_reason_for_critical(runtime_config_dev: RuntimeConfig) -> None:
    denied = check_urgency_permission(
        runtime_config_dev,
        requester_role="employee",
        requester_level=2,
        target_level=3,
        urgency_level="critical",
        urgency_reason="   ",
        require_reason_check=True,
    )
    assert denied.allowed is False

    allowed = check_urgency_permission(
        runtime_config_dev,
        requester_role="employee",
        requester_level=2,
        target_level=3,
        urgency_level="critical",
        urgency_reason="Incident production certificat expiré",
        require_reason_check=True,
    )
    assert allowed.allowed is True


def test_question_acl_visibility_and_sql_filter() -> None:
    author_id = uuid.uuid4()
    referent_id = uuid.uuid4()
    other_id = uuid.uuid4()
    g_helios = uuid.uuid4()
    g_all = uuid.uuid4()

    # Question publique standard : visible par tous
    assert (
        question_is_visible(
            other_id,
            [],
            visibility="public",
            allowed_group_ids=[],
            is_private_ephemeral=False,
            author_id=author_id,
            final_referent_id=referent_id,
        )
        is True
    )

    # Question publique éphémère privée : uniquement auteur et référent final
    assert (
        question_is_visible(
            author_id,
            [],
            visibility="public",
            allowed_group_ids=[],
            is_private_ephemeral=True,
            author_id=author_id,
            final_referent_id=referent_id,
        )
        is True
    )
    assert (
        question_is_visible(
            referent_id,
            [],
            visibility="public",
            allowed_group_ids=[],
            is_private_ephemeral=True,
            author_id=author_id,
            final_referent_id=referent_id,
        )
        is True
    )
    assert (
        question_is_visible(
            other_id,
            [g_all, g_helios],
            visibility="public",
            allowed_group_ids=[],
            is_private_ephemeral=True,
            author_id=author_id,
            final_referent_id=referent_id,
        )
        is False
    )

    # Question restreinte : même l'auteur perd l'accès si son habilitation est révoquée
    assert (
        question_is_visible(
            author_id,
            [g_all],
            visibility="restricted",
            allowed_group_ids=[g_helios],
            is_private_ephemeral=False,
            author_id=author_id,
            final_referent_id=referent_id,
        )
        is False
    )
    assert (
        question_is_visible(
            other_id,
            [g_all, g_helios],
            visibility="restricted",
            allowed_group_ids=[g_helios],
            is_private_ephemeral=False,
            author_id=author_id,
            final_referent_id=referent_id,
        )
        is True
    )
    # Visibilité inconnue -> fail-closed
    assert (
        question_is_visible(
            author_id,
            [g_helios],
            visibility="unknown",
            allowed_group_ids=[g_helios],
            is_private_ephemeral=False,
            author_id=author_id,
            final_referent_id=referent_id,
        )
        is False
    )

    # Prédicat SQL sans groupe : uniquement public
    sql_no_grp = str(
        sql_visible_question_filter(other_id, [], for_similarity_search=True).compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert "restricted" not in sql_no_grp
    assert "is_private_ephemeral IS false" in sql_no_grp
    assert "author_id" not in sql_no_grp

    # Prédicat SQL avec groupe (hors recherche similarité) : overlap && + auteur/référent
    sql_with_grp = str(
        sql_visible_question_filter(other_id, [g_helios], for_similarity_search=False).compile(
            dialect=postgresql.dialect()
        )
    )
    assert "&&" in sql_with_grp
    assert "author_id" in sql_with_grp
    assert "final_referent_id" in sql_with_grp
