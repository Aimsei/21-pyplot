"""Services métiers du domaine questions_rerouting (questions, votes, rerouting, clôture)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import check_urgency_permission, question_is_visible
from app.modules.connectors.services import build_contextualized_contact
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.identity_org.models import User
from app.modules.questions_rerouting import repositories
from app.modules.questions_rerouting.models import Question, QuestionReroute, QuestionVote
from app.modules.questions_rerouting.schemas import (
    QuestionCreateIn,
    QuestionDetailOut,
    QuestionOut,
    QuestionResolveIn,
    QuestionStatus,
    QuestionVisibility,
    RerouteCreateIn,
    RerouteStepOut,
)
from app.modules.shield_fairness.models import Solicitation
from app.modules.shield_fairness.repositories import (
    create_solicitation,
    mark_question_solicitations_status,
)


def compute_rerouting_adjustments(
    runtime_config: RuntimeConfig,
    similar_questions: list[tuple[uuid.UUID, float, uuid.UUID | None, str, list[uuid.UUID]]],
) -> dict[uuid.UUID, tuple[float, list[str]]]:
    """Calcule le bonus/malus `B_rerouting(q, u)` et ses libellés de preuve.

    Entrée : tuples `(question_id, similarity, final_referent_id, status, from_user_ids)`.
    """
    cfg = runtime_config.questions
    scores: dict[uuid.UUID, float] = {}
    reasons: dict[uuid.UUID, list[str]] = {}

    for _qid, sim, final_ref_id, status, from_uids in similar_questions:
        if sim < cfg.rerouting_similarity_threshold:
            continue
        has_reroutes = len(from_uids) > 0
        if final_ref_id is not None and (status == "resolved" or has_reroutes):
            delta = cfg.rerouting_positive_bonus * sim
            scores[final_ref_id] = scores.get(final_ref_id, 0.0) + delta
            label = (
                f"Référent final validé après redirection sur une question proche ({sim:.0%})"
                if has_reroutes
                else f"A résolu une question similaire ({sim:.0%})"
            )
            reasons.setdefault(final_ref_id, []).append(label)

        for bad_uid in set(from_uids):
            if bad_uid == final_ref_id:
                continue
            penalty = cfg.rerouting_negative_penalty * sim
            scores[bad_uid] = scores.get(bad_uid, 0.0) + penalty
            reasons.setdefault(bad_uid, []).append(
                f"A redirigé une question similaire vers un autre référent ({sim:.0%})"
            )

    bounded: dict[uuid.UUID, tuple[float, list[str]]] = {}
    for uid, raw in scores.items():
        clamped = max(cfg.rerouting_penalty_floor, min(cfg.rerouting_bonus_cap, raw))
        bounded[uid] = (round(clamped, 4), reasons.get(uid, []))
    return bounded


def format_validity_label(
    *, is_temporary: bool, is_expired: bool, expires_at: datetime | None, now: datetime
) -> str:
    """Produit le libellé lisible de validité temporelle d'une question."""
    if not is_temporary:
        return "Référence figée"
    if is_expired or (expires_at is not None and expires_at <= now):
        return "Temporaire (expirée)"
    if expires_at is not None:
        return f"Temporaire (valide jusqu'au {expires_at.strftime('%d/%m/%Y')})"
    return "Temporaire"


def _assert_question_readable(viewer: AuthenticatedUser, question: Question) -> None:
    """Vérifie la visibilité ACL d'une question ; renvoie 404 strict anti-fuite sinon."""
    if not question_is_visible(
        viewer.id,
        viewer.group_ids,
        visibility=question.visibility,
        allowed_group_ids=question.allowed_group_ids,
        is_private_ephemeral=question.is_private_ephemeral,
        author_id=question.author_id,
        final_referent_id=question.final_referent_id,
    ):
        raise NotFoundError("Question introuvable.")


def _group_codes_for_question(question: Question, group_map: dict[uuid.UUID, str]) -> list[str]:
    if question.visibility != "restricted":
        return []
    return [group_map[gid] for gid in question.allowed_group_ids if gid in group_map]


async def create_question_with_solicitation(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
    payload: QuestionCreateIn,
) -> QuestionDetailOut:
    """Enregistre une question + sa sollicitation initiale (après contrôle ACL et d'urgence)."""
    target = await session.get(User, payload.target_user_id)
    if target is None or not target.is_active:
        raise NotFoundError("Expert cible introuvable.")

    if payload.channel not in runtime_config.connectors.messaging.enabled_channels:
        raise AppError(f"Canal de messagerie non activé : {payload.channel}")

    allowed_gids = list(dict.fromkeys(payload.allowed_group_ids))
    if payload.visibility == "restricted":
        if "restricted" not in runtime_config.organization.allowed_visibility_levels:
            raise AppError(
                "Le niveau de visibilité « restricted » n'est pas autorisé par runtime.yaml."
            )
        if not allowed_gids:
            raise AppError(
                "Au moins un groupe d'habilitation est obligatoire pour une question restreinte."
            )
        existing_gids = await repositories.fetch_existing_group_ids(session, allowed_gids)
        if existing_gids != set(allowed_gids):
            raise AppError("Un ou plusieurs groupes d'habilitation sont introuvables.")
        if not current_user.is_admin and not (set(allowed_gids) <= set(current_user.group_ids)):
            raise ForbiddenError(
                "Vous ne pouvez associer que des groupes d'habilitation auxquels vous appartenez."
            )
        if not (set(allowed_gids) & set(current_user.group_ids)):
            raise ForbiddenError(
                "Vous devez appartenir à au moins un groupe autorisé pour poser une question restreinte."
            )
        target_gids = await repositories.fetch_user_group_ids(session, target.id)
        if not (set(allowed_gids) & target_gids):
            raise ForbiddenError(
                "L'expert cible n'est pas habilité pour les groupes de confidentialité sélectionnés."
            )
    else:
        allowed_gids = []

    urg_check = check_urgency_permission(
        runtime_config,
        requester_role=current_user.role,
        requester_level=current_user.hierarchy_level,
        target_level=target.hierarchy_level,
        urgency_level=payload.urgency_level,
        urgency_reason=payload.urgency_reason,
        require_reason_check=True,
    )
    if not urg_check.allowed:
        raise ForbiddenError(urg_check.reason or "Urgence non autorisée.")

    now = datetime.now(UTC)
    expires_at: datetime | None = None
    if payload.is_temporary:
        if payload.expires_at is not None:
            expires_at = (
                payload.expires_at
                if payload.expires_at.tzinfo
                else payload.expires_at.replace(tzinfo=UTC)
            )
            if expires_at <= now:
                raise AppError("La date d'expiration d'une question temporaire doit être future.")
        else:
            expires_at = now + timedelta(days=runtime_config.questions.default_temporary_ttl_days)

    vec = await embeddings.embed_one(payload.question_text, input_type="passage")
    question = Question(
        author_id=current_user.id,
        department_id=current_user.department_id,
        question_text=payload.question_text.strip(),
        embedding=vec,
        initial_referent_id=target.id,
        final_referent_id=target.id,
        status="open",
        is_temporary=payload.is_temporary,
        expires_at=expires_at,
        is_expired=False,
        visibility=payload.visibility,
        allowed_group_ids=allowed_gids,
        is_private_ephemeral=payload.is_private_ephemeral,
    )
    session.add(question)
    await session.flush()

    sol = Solicitation(
        question_id=question.id,
        requester_id=current_user.id,
        target_user_id=target.id,
        requester_department_id=current_user.department_id,
        target_department_id=target.department_id,
        primary_skill_id=payload.primary_skill_id,
        urgency_level=payload.urgency_level,
        urgency_reason=payload.urgency_reason,
        channel=payload.channel,
        status="sent",
    )
    await create_solicitation(session, sol)
    await session.commit()

    detail = await get_question_detail(session, runtime_config, current_user, question.id)
    detail.contact = build_contextualized_contact(
        runtime_config,
        target_name=target.full_name,
        target_email=target.email,
        requester_name=current_user.full_name,
        question_text=question.question_text,
        urgency_level=payload.urgency_level,
    )
    return detail


async def list_questions(
    session: AsyncSession,
    current_user: AuthenticatedUser,
    *,
    mine: bool = False,
    targeted_to_me: bool = False,
    status: str | None = None,
    include_expired: bool = True,
) -> list[QuestionOut]:
    rows = await repositories.list_questions(
        session,
        current_user.id,
        viewer_group_ids=current_user.group_ids,
        mine=mine,
        targeted_to_me=targeted_to_me,
        status=status,
        include_expired=include_expired,
    )
    has_restricted = any(r[0].visibility == "restricted" for r in rows)
    gmap = await repositories.fetch_group_code_map(session) if has_restricted else {}
    now = datetime.now(UTC)
    return [
        QuestionOut(
            id=q.id,
            author_id=q.author_id,
            author_name=author_name,
            department_name=dept_name,
            question_text=q.question_text,
            initial_referent_id=q.initial_referent_id,
            initial_referent_name=init_name,
            final_referent_id=q.final_referent_id,
            final_referent_name=final_name,
            final_referent_email=final_email,
            status=cast(QuestionStatus, q.status),
            resolution_notes=q.resolution_notes,
            resolution_links=list(q.resolution_links),
            resolution_attachment_ref=q.resolution_attachment_ref,
            is_temporary=q.is_temporary,
            expires_at=q.expires_at,
            is_expired=q.is_expired or (q.expires_at is not None and q.expires_at <= now),
            visibility=cast(QuestionVisibility, q.visibility),
            allowed_group_codes=_group_codes_for_question(q, gmap),
            is_private_ephemeral=q.is_private_ephemeral,
            usefulness_score=q.usefulness_score,
            my_vote=my_vote,
            reroute_count=rcount,
            created_at=q.created_at,
            updated_at=q.updated_at,
        )
        for q, author_name, dept_name, init_name, final_name, final_email, my_vote, rcount in rows
    ]


async def get_question_detail(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
    question_id: uuid.UUID,
) -> QuestionDetailOut:
    row = await repositories.fetch_question_row(session, question_id, current_user.id)
    if row is None:
        raise NotFoundError("Question introuvable.")
    q, author_name, dept_name, init_name, final_name, final_email, my_vote = row
    _assert_question_readable(current_user, q)
    gmap = await repositories.fetch_group_code_map(session) if q.visibility == "restricted" else {}
    reroute_rows = await repositories.fetch_reroutes(session, question_id)
    reroutes = [
        RerouteStepOut(
            id=step.id,
            step_order=step.step_order,
            from_user_id=step.from_user_id,
            from_user_name=fname,
            to_user_id=step.to_user_id,
            to_user_name=tname,
            redirected_by_name=bname,
            reason=step.reason,
            created_at=step.created_at,
        )
        for step, fname, tname, bname in reroute_rows
    ]
    contact = None
    if final_name and final_email:
        contact = build_contextualized_contact(
            runtime_config,
            target_name=final_name,
            target_email=final_email,
            requester_name=current_user.full_name,
            question_text=q.question_text,
        )
    now = datetime.now(UTC)
    return QuestionDetailOut(
        id=q.id,
        author_id=q.author_id,
        author_name=author_name,
        department_name=dept_name,
        question_text=q.question_text,
        initial_referent_id=q.initial_referent_id,
        initial_referent_name=init_name,
        final_referent_id=q.final_referent_id,
        final_referent_name=final_name,
        final_referent_email=final_email,
        status=cast(QuestionStatus, q.status),
        resolution_notes=q.resolution_notes,
        resolution_links=list(q.resolution_links),
        resolution_attachment_ref=q.resolution_attachment_ref,
        is_temporary=q.is_temporary,
        expires_at=q.expires_at,
        is_expired=q.is_expired or (q.expires_at is not None and q.expires_at <= now),
        visibility=cast(QuestionVisibility, q.visibility),
        allowed_group_codes=_group_codes_for_question(q, gmap),
        is_private_ephemeral=q.is_private_ephemeral,
        usefulness_score=q.usefulness_score,
        my_vote=my_vote,
        reroute_count=len(reroutes),
        created_at=q.created_at,
        updated_at=q.updated_at,
        reroutes=reroutes,
        contact=contact,
    )


async def vote_question(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
    question_id: uuid.UUID,
    *,
    is_useful: bool,
) -> QuestionDetailOut:
    question = await session.get(Question, question_id)
    if question is None:
        raise NotFoundError("Question introuvable.")
    _assert_question_readable(current_user, question)
    if question.author_id == current_user.id:
        raise ForbiddenError("Vous ne pouvez pas voter sur une question que vous avez posée.")

    existing = await session.get(QuestionVote, (question_id, current_user.id))
    if existing is None:
        session.add(
            QuestionVote(question_id=question_id, user_id=current_user.id, is_useful=is_useful)
        )
        question.usefulness_score += 1 if is_useful else -1
    elif existing.is_useful == is_useful:
        # Re-cliquer sur le même choix annule le vote (toggle)
        await session.delete(existing)
        question.usefulness_score -= 1 if is_useful else -1
    else:
        existing.is_useful = is_useful
        question.usefulness_score += 2 if is_useful else -2

    await session.commit()
    return await get_question_detail(session, runtime_config, current_user, question_id)


async def resolve_question(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
    question_id: uuid.UUID,
    payload: QuestionResolveIn,
) -> QuestionDetailOut:
    """Clôture et compte-rendu libre — réservés STRICTEMENT au demandeur (anti-surcharge expert)."""
    question = await session.get(Question, question_id)
    if question is None:
        raise NotFoundError("Question introuvable.")
    _assert_question_readable(current_user, question)
    if question.author_id != current_user.id:
        raise ForbiddenError(
            "Seul le demandeur initial peut renseigner le statut et le compte-rendu de résolution."
        )

    cleaned_links = [lnk.strip() for lnk in payload.resolution_links if lnk.strip()]
    question.status = payload.status
    question.resolution_notes = (
        payload.resolution_notes.strip()
        if payload.resolution_notes and payload.resolution_notes.strip()
        else None
    )
    question.resolution_links = cleaned_links
    question.resolution_attachment_ref = (
        payload.resolution_attachment_ref.strip()
        if payload.resolution_attachment_ref and payload.resolution_attachment_ref.strip()
        else None
    )
    await mark_question_solicitations_status(
        session,
        question.id,
        from_status="sent",
        new_status=payload.status,
    )
    await session.commit()
    return await get_question_detail(session, runtime_config, current_user, question_id)


async def reroute_question(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
    question_id: uuid.UUID,
    payload: RerouteCreateIn,
) -> QuestionDetailOut:
    """Enregistre un saut `from_user -> to_user` dans la chaîne de rerouting."""
    question = await session.get(Question, question_id)
    if question is None:
        raise NotFoundError("Question introuvable.")
    _assert_question_readable(current_user, question)

    can_reroute = (
        current_user.id in (question.author_id, question.final_referent_id)
        or current_user.is_manager_or_admin
    )
    if not can_reroute:
        raise ForbiddenError(
            "Seul le demandeur, le référent actuel ou un manager peut rediriger cette question."
        )

    new_target = await session.get(User, payload.to_user_id)
    if new_target is None or not new_target.is_active:
        raise NotFoundError("Nouveau référent introuvable.")

    if question.visibility == "restricted":
        new_target_groups = await repositories.fetch_user_group_ids(session, new_target.id)
        if not (set(question.allowed_group_ids) & new_target_groups):
            raise ForbiddenError(
                "Le nouveau référent n'est pas habilité pour recevoir cette question restreinte."
            )

    from_uid = question.final_referent_id or current_user.id
    if from_uid == new_target.id:
        raise AppError("Le nouveau référent doit être différent du référent actuel.")

    next_step = (await repositories.get_max_step_order(session, question.id)) + 1
    session.add(
        QuestionReroute(
            question_id=question.id,
            from_user_id=from_uid,
            to_user_id=new_target.id,
            redirected_by_id=current_user.id,
            step_order=next_step,
            reason=payload.reason.strip() if payload.reason else None,
        )
    )
    await mark_question_solicitations_status(
        session,
        question.id,
        from_status="sent",
        target_user_id=from_uid,
        new_status="rerouted",
    )
    question.final_referent_id = new_target.id

    req_dept_id = question.department_id or current_user.department_id
    await create_solicitation(
        session,
        Solicitation(
            question_id=question.id,
            requester_id=question.author_id or current_user.id,
            target_user_id=new_target.id,
            requester_department_id=req_dept_id,
            target_department_id=new_target.department_id,
            urgency_level="normal",
            channel=runtime_config.connectors.messaging.default_channel,
            status="sent",
        ),
    )
    await session.commit()
    return await get_question_detail(session, runtime_config, current_user, question.id)
