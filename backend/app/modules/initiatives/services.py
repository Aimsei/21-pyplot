"""Services métiers du domaine initiatives (ACL, paternité, workflow, doublons, esprit critique)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import InitiativeStatus, RuntimeConfig, VisibilityLevel
from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.modules.auth_acl.schemas import AccessLevel, AuthenticatedUser
from app.modules.auth_acl.services import initiative_access_level
from app.modules.embeddings_client.services import (
    EmbeddingsPort,
    compute_initiative_embeddings,
)
from app.modules.identity_org.models import Department, User
from app.modules.initiatives import repositories
from app.modules.initiatives.models import (
    Initiative,
    InitiativeLink,
    InitiativeMember,
    InitiativeSkill,
)
from app.modules.initiatives.schemas import (
    CriticalFriendOut,
    InitiativeCreateIn,
    InitiativeDecisionIn,
    InitiativeDetailOut,
    InitiativeLinkOut,
    InitiativeMemberOut,
    InitiativeMergeIn,
    InitiativeOut,
    InitiativeUpdateIn,
    MemberRole,
    SimilarityCheckIn,
    SimilarityCheckOut,
    SimilarityMatchOut,
)


def _status_label(runtime_config: RuntimeConfig, status: str) -> str:
    return runtime_config.initiatives.status_labels.get(cast(InitiativeStatus, status), status)


def _assert_initiative_readable(viewer: AuthenticatedUser, init: Initiative) -> AccessLevel:
    """Vérifie ACL + visibilité `pending_validation` (404 strict anti-fuite d'existence)."""
    access = initiative_access_level(viewer.group_ids, init.visibility, init.allowed_group_ids)
    if access == "none":
        raise NotFoundError("Initiative introuvable.")
    if (
        init.status == "pending_validation"
        and not viewer.is_manager_or_admin
        and init.created_by != viewer.id
    ):
        raise NotFoundError("Initiative introuvable.")
    return access


def assert_status_transition_allowed(
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    *,
    current_status: str,
    target_status: str,
) -> None:
    """Empêche un non-manager de contourner la file `pending_validation` ou de promouvoir un projet."""
    if viewer.is_manager_or_admin or target_status == current_status:
        return
    if current_status == "pending_validation" and target_status != "archived":
        raise ForbiddenError(
            "Seul un manager peut valider ou changer le statut d'une initiative en attente."
        )
    if target_status in ("scoping", "in_progress", "deployed"):
        raise ForbiddenError("Seul un manager peut promouvoir une initiative à ce statut.")
    if (
        current_status == "archived"
        and target_status == "idea"
        and runtime_config.initiatives.manager_validation_required
    ):
        raise ForbiddenError("Seul un manager peut réactiver une initiative archivée.")


async def _assert_groups_and_skills_exist(
    session: AsyncSession,
    *,
    group_ids: Sequence[uuid.UUID] | None = None,
    skill_ids: Sequence[uuid.UUID] | None = None,
) -> None:
    if group_ids:
        unique_g = set(group_ids)
        found_g = await repositories.fetch_existing_group_ids(session, list(unique_g))
        if found_g != unique_g:
            raise AppError("Un ou plusieurs groupes d'habilitation sont introuvables.")
    if skill_ids:
        unique_s = set(skill_ids)
        found_s = await repositories.fetch_existing_skill_ids(session, list(unique_s))
        if found_s != unique_s:
            raise AppError("Une ou plusieurs compétences sont introuvables.")


def _project_initiative_out(
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    init: Initiative,
    dept_name: str,
    creator_name: str,
    validator_name: str | None,
    group_codes_map: dict[uuid.UUID, str],
    skills: list[str],
    co_initiators: list[str],
) -> InitiativeOut:
    """Applique la projection ACL sur `full_description` et `allowed_group_codes`."""
    access = initiative_access_level(viewer.group_ids, init.visibility, init.allowed_group_ids)
    if access == "none":
        raise NotFoundError("Initiative introuvable.")
    is_redacted = access == "summary"
    return InitiativeOut(
        id=init.id,
        title=init.title,
        public_summary=init.public_summary,
        full_description=None if is_redacted else init.full_description,
        is_summary_redacted=is_redacted,
        visibility=cast(VisibilityLevel, init.visibility),
        allowed_group_codes=(
            []
            if is_redacted
            else [group_codes_map[gid] for gid in init.allowed_group_ids if gid in group_codes_map]
        ),
        status=cast(InitiativeStatus, init.status),
        status_label=_status_label(runtime_config, init.status),
        archive_reason=init.archive_reason,
        department_id=init.department_id,
        department_name=dept_name,
        created_by=init.created_by,
        created_by_name=creator_name,
        created_at=init.created_at,
        validated_by_name=validator_name,
        validated_at=init.validated_at,
        validation_comment=init.validation_comment,
        updated_at=init.updated_at,
        skills=skills,
        co_initiators=co_initiators,
    )


async def list_initiatives(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    *,
    status: str | None = None,
    department_id: uuid.UUID | None = None,
    visibility: str | None = None,
    q: str | None = None,
) -> list[InitiativeOut]:
    rows = await repositories.list_visible_initiatives(
        session,
        viewer_group_ids=viewer.group_ids,
        viewer_id=viewer.id,
        is_manager_or_admin=viewer.is_manager_or_admin,
        status=status,
        department_id=department_id,
        visibility=visibility,
        text_query=q,
    )
    iids = [r[0].id for r in rows]
    gmap = await repositories.fetch_group_code_map(session)
    skills_map = await repositories.fetch_skills_by_initiatives(session, iids)
    co_map = await repositories.fetch_co_initiators_by_initiatives(session, iids)
    return [
        _project_initiative_out(
            runtime_config,
            viewer,
            init,
            dname,
            cname,
            vname,
            gmap,
            skills_map.get(init.id, []),
            co_map.get(init.id, []),
        )
        for init, dname, cname, vname in rows
    ]


async def get_initiative_detail(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    initiative_id: uuid.UUID,
) -> InitiativeDetailOut:
    row = await repositories.fetch_initiative_row(session, initiative_id)
    if row is None:
        raise NotFoundError("Initiative introuvable.")
    init, dname, cname, vname = row
    # 404 strict sur `restricted` non autorisé ou `pending_validation` d'un tiers
    _assert_initiative_readable(viewer, init)

    gmap = await repositories.fetch_group_code_map(session)
    skills_map = await repositories.fetch_skills_by_initiatives(session, [init.id])
    co_map = await repositories.fetch_co_initiators_by_initiatives(session, [init.id])
    base = _project_initiative_out(
        runtime_config,
        viewer,
        init,
        dname,
        cname,
        vname,
        gmap,
        skills_map.get(init.id, []),
        co_map.get(init.id, []),
    )
    member_rows = await repositories.fetch_initiative_members(session, init.id)
    members = [
        InitiativeMemberOut(
            user_id=u.id,
            full_name=u.full_name,
            email=u.email,
            department_name=mdname,
            role=cast(MemberRole, m.role),
            joined_at=m.joined_at,
        )
        for m, u, mdname in member_rows
    ]
    link_rows = await repositories.fetch_visible_initiative_links(
        session, init.id, viewer.group_ids
    )
    links = [
        InitiativeLinkOut(
            id=lnk.id,
            source_initiative_id=lnk.source_initiative_id,
            source_title=stitle,
            target_initiative_id=lnk.target_initiative_id,
            target_title=ttitle,
            link_type=lnk.link_type,
            similarity_score=lnk.similarity_score,
            notes=lnk.notes,
            created_at=lnk.created_at,
        )
        for lnk, stitle, ttitle in link_rows
    ]
    return InitiativeDetailOut(**base.model_dump(), members=members, links=links)


async def check_similarity(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    payload: SimilarityCheckIn,
) -> SimilarityCheckOut:
    """Détection temps réel de doublons (> 0,85) et synergies (0,70–0,85), y compris archivés.

    Exécute séparément la requête `public_embedding` et la requête `private_embedding` (ACL).
    """
    cfg = runtime_config.initiatives
    draft_text = " ".join(
        p.strip()
        for p in (payload.title, payload.public_summary, payload.full_description or "")
        if p and p.strip()
    )
    if len(draft_text) < 4:
        return SimilarityCheckOut(
            duplicate_threshold=cfg.duplicate_threshold,
            synergy_threshold=cfg.synergy_threshold,
            duplicates=[],
            synergies=[],
        )

    q_vec = await embeddings.embed_one(draft_text, input_type="query")

    pub_rows = await repositories.search_public_similarity(
        session,
        query_vector=q_vec,
        include_archived=cfg.include_archived_in_similarity,
        exclude_id=payload.exclude_initiative_id,
        min_score=cfg.synergy_threshold,
    )
    priv_rows = await repositories.search_private_similarity(
        session,
        query_vector=q_vec,
        viewer_group_ids=viewer.group_ids,
        include_archived=cfg.include_archived_in_similarity,
        exclude_id=payload.exclude_initiative_id,
        min_score=cfg.synergy_threshold,
    )

    merged: dict[uuid.UUID, tuple[Initiative, str, str, float]] = {}
    for item in (*pub_rows, *priv_rows):
        iid = item[0].id
        if iid not in merged or item[3] > merged[iid][3]:
            merged[iid] = item

    duplicates: list[SimilarityMatchOut] = []
    synergies: list[SimilarityMatchOut] = []
    for init, dname, cname, score in sorted(merged.values(), key=lambda x: x[3], reverse=True):
        is_dup = score > cfg.duplicate_threshold
        match = SimilarityMatchOut(
            initiative_id=init.id,
            title=init.title,
            public_summary=init.public_summary,
            status=cast(InitiativeStatus, init.status),
            status_label=_status_label(runtime_config, init.status),
            archive_reason=init.archive_reason,
            visibility=cast(VisibilityLevel, init.visibility),
            department_name=dname,
            created_by_name=cname,
            created_at=init.created_at,
            similarity_score=round(score, 4),
            match_kind="duplicate" if is_dup else "synergy",
        )
        if is_dup:
            duplicates.append(match)
        else:
            synergies.append(match)

    return SimilarityCheckOut(
        duplicate_threshold=cfg.duplicate_threshold,
        synergy_threshold=cfg.synergy_threshold,
        duplicates=duplicates,
        synergies=synergies,
    )


async def create_initiative(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    payload: InitiativeCreateIn,
) -> InitiativeDetailOut:
    """Crée un projet ou une idée avec paternité horodatée et routage workflow runtime."""
    if payload.visibility not in runtime_config.organization.allowed_visibility_levels:
        raise AppError(
            f"Le niveau de visibilité « {payload.visibility} » n'est pas autorisé par runtime.yaml."
        )
    allowed_gids = list(dict.fromkeys(payload.allowed_group_ids))
    skill_ids = list(dict.fromkeys(payload.skill_ids))
    if not viewer.is_manager_or_admin and payload.status != "idea":
        raise ForbiddenError(
            "Seul un manager peut créer une initiative directement dans un statut autre que « Idée »."
        )
    if payload.visibility in ("summary_only", "restricted") and not allowed_gids:
        raise AppError(
            "Au moins un groupe d'habilitation est obligatoire pour une initiative "
            "`summary_only` ou `restricted`."
        )
    if payload.visibility != "public":
        await _assert_groups_and_skills_exist(session, group_ids=allowed_gids, skill_ids=skill_ids)
        if not viewer.is_admin and not (set(allowed_gids) <= set(viewer.group_ids)):
            raise ForbiddenError(
                "Vous ne pouvez associer que des groupes d'habilitation auxquels vous appartenez."
            )
    else:
        await _assert_groups_and_skills_exist(session, skill_ids=skill_ids)
    if payload.visibility == "restricted" and not (set(allowed_gids) & set(viewer.group_ids)):
        raise ForbiddenError(
            "Vous devez appartenir à au moins un des groupes autorisés pour créer une initiative restreinte."
        )

    dept_id = payload.department_id or viewer.department_id
    if await session.get(Department, dept_id) is None:
        raise NotFoundError("Département introuvable.")

    # Workflow configurable (couche 20 %) : validation manager obligatoire vs base libre
    initial_status: str = payload.status
    validated_by: uuid.UUID | None = None
    validated_at: datetime | None = None
    if payload.status == "idea" and runtime_config.initiatives.manager_validation_required:
        if viewer.is_manager_or_admin:
            initial_status = "idea"
            validated_by = viewer.id
            validated_at = datetime.now(UTC)
        else:
            initial_status = "pending_validation"

    pair = await compute_initiative_embeddings(
        embeddings,
        visibility=payload.visibility,
        title=payload.title.strip(),
        public_summary=payload.public_summary.strip(),
        full_description=payload.full_description.strip() if payload.full_description else None,
    )

    init = Initiative(
        title=payload.title.strip(),
        public_summary=payload.public_summary.strip(),
        full_description=payload.full_description.strip() if payload.full_description else None,
        public_embedding=pair.public_embedding,
        private_embedding=pair.private_embedding,
        visibility=payload.visibility,
        allowed_group_ids=allowed_gids if payload.visibility != "public" else [],
        status=initial_status,
        department_id=dept_id,
        created_by=viewer.id,
        validated_by=validated_by,
        validated_at=validated_at,
    )
    session.add(init)
    await session.flush()

    session.add(InitiativeMember(initiative_id=init.id, user_id=viewer.id, role="initiator"))
    for mid in dict.fromkeys(payload.member_user_ids):
        if mid != viewer.id and await session.get(User, mid) is not None:
            session.add(InitiativeMember(initiative_id=init.id, user_id=mid, role="contributor"))
    for sid in skill_ids:
        session.add(InitiativeSkill(initiative_id=init.id, skill_id=sid))

    await session.commit()
    return await get_initiative_detail(session, runtime_config, viewer, init.id)


async def update_initiative(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    initiative_id: uuid.UUID,
    payload: InitiativeUpdateIn,
) -> InitiativeDetailOut:
    init = await session.get(Initiative, initiative_id)
    if init is None:
        raise NotFoundError("Initiative introuvable.")
    access = _assert_initiative_readable(viewer, init)
    if init.created_by != viewer.id and not viewer.is_manager_or_admin:
        raise ForbiddenError("Seul l'auteur ou un manager peut modifier cette initiative.")
    if access == "summary" and payload.full_description is not None:
        raise ForbiddenError(
            "Vous n'êtes pas habilité à modifier la description détaillée de cette initiative."
        )

    target_visibility = payload.visibility if payload.visibility is not None else init.visibility
    if payload.visibility is not None and (
        payload.visibility not in runtime_config.organization.allowed_visibility_levels
    ):
        raise AppError("Niveau de visibilité non autorisé.")

    dedup_groups = (
        list(dict.fromkeys(payload.allowed_group_ids))
        if payload.allowed_group_ids is not None
        else list(init.allowed_group_ids)
    )
    dedup_skills = list(dict.fromkeys(payload.skill_ids)) if payload.skill_ids is not None else None
    await _assert_groups_and_skills_exist(
        session,
        group_ids=dedup_groups if payload.allowed_group_ids is not None else None,
        skill_ids=dedup_skills,
    )
    if target_visibility in ("summary_only", "restricted") and not dedup_groups:
        raise AppError("Au moins un groupe d'habilitation est requis.")
    if (
        target_visibility != "public"
        and payload.allowed_group_ids is not None
        and (not viewer.is_admin and not (set(dedup_groups) <= set(viewer.group_ids)))
    ):
        raise ForbiddenError(
            "Vous ne pouvez associer que des groupes d'habilitation auxquels vous appartenez."
        )
    if target_visibility == "restricted" and not (set(dedup_groups) & set(viewer.group_ids)):
        raise ForbiddenError(
            "Vous devez appartenir à au moins un des groupes autorisés pour une initiative restreinte."
        )

    if payload.status is not None:
        assert_status_transition_allowed(
            runtime_config,
            viewer,
            current_status=init.status,
            target_status=payload.status,
        )

    reindex = False
    if payload.title is not None:
        init.title = payload.title.strip()
        reindex = True
    if payload.public_summary is not None:
        init.public_summary = payload.public_summary.strip()
        reindex = True
    if payload.full_description is not None:
        init.full_description = payload.full_description.strip() or None
        reindex = True
    if payload.visibility is not None:
        init.visibility = payload.visibility
        reindex = True
    if payload.allowed_group_ids is not None:
        init.allowed_group_ids = dedup_groups
    if init.visibility == "public":
        init.allowed_group_ids = []

    if payload.status is not None:
        if payload.status == "archived":
            reason = (payload.archive_reason or init.archive_reason or "").strip()
            if runtime_config.initiatives.require_archive_reason and not reason:
                raise AppError("Un motif d'archivage est obligatoire.")
            init.archive_reason = reason
        init.status = payload.status
    elif payload.archive_reason is not None:
        init.archive_reason = payload.archive_reason.strip() or None

    if dedup_skills is not None:
        await repositories.replace_initiative_skills(session, init.id, dedup_skills)

    if reindex:
        pair = await compute_initiative_embeddings(
            embeddings,
            visibility=init.visibility,
            title=init.title,
            public_summary=init.public_summary,
            full_description=init.full_description,
        )
        init.public_embedding = pair.public_embedding
        init.private_embedding = pair.private_embedding

    await session.commit()
    return await get_initiative_detail(session, runtime_config, viewer, init.id)


async def decide_pending_initiative(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    manager: AuthenticatedUser,
    initiative_id: uuid.UUID,
    payload: InitiativeDecisionIn,
) -> InitiativeDetailOut:
    """File de validation manager (approuver en idée/cadrage ou archiver avec motif)."""
    init = await session.get(Initiative, initiative_id)
    if init is None:
        raise NotFoundError("Initiative introuvable.")
    if (
        initiative_access_level(manager.group_ids, init.visibility, init.allowed_group_ids)
        == "none"
    ):
        raise NotFoundError("Initiative introuvable.")
    if init.status != "pending_validation":
        raise ConflictError("Cette initiative n'est pas en attente de validation manager.")
    if (
        runtime_config.initiatives.restrict_validation_to_same_department
        and not manager.is_admin
        and manager.role != "director"
        and init.department_id != manager.department_id
    ):
        raise ForbiddenError(
            "Vous ne pouvez valider que les idées soumises dans votre département."
        )

    now = datetime.now(UTC)
    if payload.decision == "approve_idea":
        init.status = "idea"
    elif payload.decision == "approve_scoping":
        init.status = "scoping"
    else:
        reason = (payload.comment or "").strip()
        if not reason:
            raise AppError("Un motif est obligatoire pour rejeter et archiver une idée.")
        init.status = "archived"
        init.archive_reason = reason

    init.validated_by = manager.id
    init.validated_at = now
    init.validation_comment = payload.comment.strip() if payload.comment else None
    await session.commit()
    return await get_initiative_detail(session, runtime_config, manager, init.id)


async def merge_initiatives(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    source_id: uuid.UUID,
    payload: InitiativeMergeIn,
) -> InitiativeDetailOut:
    """Fusionne `source` dans `target` tout en préservant les auteurs en `co_initiator`."""
    if source_id == payload.target_initiative_id:
        raise AppError("Impossible de fusionner une initiative avec elle-même.")
    source = await session.get(Initiative, source_id)
    target = await session.get(Initiative, payload.target_initiative_id)
    if source is None or target is None:
        raise NotFoundError("Initiative source ou cible introuvable.")
    _assert_initiative_readable(viewer, source)
    _assert_initiative_readable(viewer, target)

    if source.created_by != viewer.id and not viewer.is_manager_or_admin:
        raise ForbiddenError("Seul l'auteur ou un manager peut fusionner cette initiative.")

    # Préservation inaltérable de la paternité : auteurs source -> co_initiator sur target
    src_authors = (
        await session.scalars(
            select(InitiativeMember.user_id).where(
                InitiativeMember.initiative_id == source.id,
                InitiativeMember.role.in_(["initiator", "co_initiator"]),
            )
        )
    ).all()
    author_ids = list(dict.fromkeys([source.created_by, *src_authors]))
    for auid in author_ids:
        if auid == target.created_by:
            continue
        exists = await session.scalar(
            select(InitiativeMember).where(
                InitiativeMember.initiative_id == target.id,
                InitiativeMember.user_id == auid,
                InitiativeMember.role == "co_initiator",
            )
        )
        if exists is None:
            session.add(
                InitiativeMember(
                    initiative_id=target.id,
                    user_id=auid,
                    role="co_initiator",
                )
            )

    source.status = "archived"
    source.archive_reason = (
        f"Fusionnée dans « {target.title} » (paternité conservée en co-initiateur)."
    )
    session.add(
        InitiativeLink(
            source_initiative_id=source.id,
            target_initiative_id=target.id,
            link_type="merged_into",
            created_by=viewer.id,
            notes=payload.notes.strip() if payload.notes else None,
        )
    )
    await session.commit()
    return await get_initiative_detail(session, runtime_config, viewer, target.id)


async def suggest_critical_friends(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    initiative_id: uuid.UUID,
) -> list[CriticalFriendOut]:
    """Propose des profils volontaires « Esprit critique » d'autres départements."""
    cfg = runtime_config.initiatives.critical_friend
    if not cfg.enabled:
        return []
    init = await session.get(Initiative, initiative_id)
    if init is None:
        raise NotFoundError("Initiative introuvable.")
    _assert_initiative_readable(viewer, init)

    members = await repositories.fetch_initiative_members(session, init.id)
    member_ids = [m.user_id for m, _, _ in members]
    init_skills_map = await repositories.fetch_skills_by_initiatives(session, [init.id])
    init_skills = set(init_skills_map.get(init.id, []))

    candidates = await repositories.fetch_volunteer_reviewers(
        session,
        excluded_user_ids=member_ids,
        excluded_department_id=init.department_id if cfg.require_different_department else None,
    )
    scored: list[tuple[int, CriticalFriendOut]] = []
    for u, dname, jtitle, usk in candidates:
        complementary = [s for s in usk if s not in init_skills] or usk[:3]
        avail_bonus = 2 if u.availability_status == "open" else 0
        rank_key = len(complementary) + avail_bonus
        reason = (
            f"Volontaire hors département ({dname}) avec regard complémentaire sur : "
            + ", ".join(complementary[:3])
            if complementary
            else f"Volontaire hors département ({dname})"
        )
        scored.append(
            (
                rank_key,
                CriticalFriendOut(
                    user_id=u.id,
                    full_name=u.full_name,
                    email=u.email,
                    department_name=dname,
                    job_title=jtitle,
                    complementary_skills=complementary[:4],
                    availability_status=u.availability_status,
                    reason=reason,
                ),
            )
        )
    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[: cfg.max_suggestions]]
