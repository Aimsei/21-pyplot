"""Services métiers du domaine identity_org (profil, fiches de poste, onboarding, passation)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig, UserRole
from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.modules.auth_acl.models import SecurityGroup
from app.modules.auth_acl.repositories import fetch_user_with_context
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import ROLE_HIERARCHY_RANK
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.identity_org import repositories
from app.modules.identity_org.models import Department, JobDescription, User
from app.modules.identity_org.schemas import (
    DepartmentOut,
    HandoverInitiativeItem,
    HandoverKitOut,
    HandoverQuestionItem,
    HandoverSuccessorSuggestion,
    JobDescriptionCreateIn,
    JobDescriptionOut,
    JobDescriptionUpdateIn,
    OnboardUserIn,
    SecurityGroupOut,
    UserAssignmentUpdateIn,
    UserDirectoryItem,
    UserProfileOut,
)
from app.modules.shield_fairness.repositories import get_user_7d_load
from app.modules.shield_fairness.schemas import AvailabilityStatus, AvailabilityUpdateIn
from app.modules.shield_fairness.services import (
    compute_focus_cooldown_until,
    compute_smoothing_multiplier,
    validate_focus_window,
)
from app.modules.skills_profile.services import get_profile_skills


async def list_departments(session: AsyncSession) -> list[DepartmentOut]:
    depts = await repositories.list_departments(session)
    return [
        DepartmentOut(
            id=d.id,
            code=d.code,
            name=d.name,
            site_location=d.site_location,
            parent_department_id=d.parent_department_id,
        )
        for d in depts
    ]


def assert_can_assign_privileges(
    actor: AuthenticatedUser,
    *,
    target_user_id: uuid.UUID | None = None,
    existing_target_role: UserRole | None = None,
    new_role: UserRole | None = None,
    new_hierarchy_level: int | None = None,
    new_group_ids: Sequence[uuid.UUID] | None = None,
) -> None:
    """Empêche toute escalade de privilèges ou attribution de groupe non détenu (RBAC strict)."""
    if actor.is_admin:
        return

    if (
        target_user_id is not None
        and target_user_id == actor.id
        and (new_role is not None or new_hierarchy_level is not None or new_group_ids is not None)
    ):
        raise ForbiddenError(
            "Vous ne pouvez pas modifier votre propre rôle, niveau hiérarchique ou vos habilitations."
        )

    if existing_target_role is not None and (
        existing_target_role in ("admin", "director")
        or ROLE_HIERARCHY_RANK[existing_target_role] > ROLE_HIERARCHY_RANK[actor.role]
    ):
        raise ForbiddenError("Seul un administrateur peut modifier ce compte.")

    if new_role is not None and (
        new_role in ("admin", "director")
        or ROLE_HIERARCHY_RANK[new_role] > ROLE_HIERARCHY_RANK[actor.role]
    ):
        raise ForbiddenError(f"Vous ne pouvez pas attribuer le rôle « {new_role} ».")

    if new_hierarchy_level is not None and new_hierarchy_level > actor.hierarchy_level:
        raise ForbiddenError(
            "Vous ne pouvez pas attribuer un niveau hiérarchique supérieur au vôtre."
        )

    if new_group_ids is not None and not (set(new_group_ids) <= set(actor.group_ids)):
        raise ForbiddenError(
            "Vous ne pouvez attribuer que des groupes d'habilitation auxquels vous appartenez."
        )


async def list_security_groups(
    session: AsyncSession,
    *,
    viewer: AuthenticatedUser | None = None,
) -> list[SecurityGroupOut]:
    """Retourne les groupes visibles : tous pour `admin`, uniquement ses groupes sinon."""
    allowed_ids = None if (viewer is None or viewer.is_admin) else viewer.group_ids
    groups = await repositories.list_security_groups(session, allowed_ids=allowed_ids)
    return [
        SecurityGroupOut(id=g.id, code=g.code, name=g.name, description=g.description)
        for g in groups
    ]


async def list_job_descriptions(
    session: AsyncSession, department_id: uuid.UUID | None = None
) -> list[JobDescriptionOut]:
    rows = await repositories.list_job_descriptions(session, department_id=department_id)
    return [
        JobDescriptionOut(
            id=jd.id,
            department_id=jd.department_id,
            department_name=dname,
            title=jd.title,
            summary=jd.summary,
            responsibilities=jd.responsibilities,
            updated_at=jd.updated_at,
        )
        for jd, dname in rows
    ]


async def create_job_description(
    session: AsyncSession, embeddings: EmbeddingsPort, payload: JobDescriptionCreateIn
) -> JobDescriptionOut:
    dept = await session.get(Department, payload.department_id)
    if dept is None:
        raise NotFoundError("Département introuvable.")
    vec = await embeddings.embed_one(
        f"{payload.title}. {payload.summary} {payload.responsibilities}",
        input_type="passage",
    )
    jd = JobDescription(
        department_id=payload.department_id,
        title=payload.title.strip(),
        summary=payload.summary.strip(),
        responsibilities=payload.responsibilities.strip(),
        embedding=vec,
    )
    session.add(jd)
    await session.commit()
    await session.refresh(jd)
    return JobDescriptionOut(
        id=jd.id,
        department_id=jd.department_id,
        department_name=dept.name,
        title=jd.title,
        summary=jd.summary,
        responsibilities=jd.responsibilities,
        updated_at=jd.updated_at,
    )


async def update_job_description(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    job_id: uuid.UUID,
    payload: JobDescriptionUpdateIn,
) -> JobDescriptionOut:
    jd = await session.get(JobDescription, job_id)
    if jd is None:
        raise NotFoundError("Fiche de poste introuvable.")
    if payload.department_id is not None:
        dept = await session.get(Department, payload.department_id)
        if dept is None:
            raise NotFoundError("Département introuvable.")
        jd.department_id = payload.department_id
    else:
        dept = await session.get(Department, jd.department_id)

    text_changed = False
    if payload.title is not None:
        jd.title = payload.title.strip()
        text_changed = True
    if payload.summary is not None:
        jd.summary = payload.summary.strip()
        text_changed = True
    if payload.responsibilities is not None:
        jd.responsibilities = payload.responsibilities.strip()
        text_changed = True

    if text_changed:
        jd.embedding = await embeddings.embed_one(
            f"{jd.title}. {jd.summary} {jd.responsibilities}",
            input_type="passage",
        )
    await session.commit()
    await session.refresh(jd)
    return JobDescriptionOut(
        id=jd.id,
        department_id=jd.department_id,
        department_name=dept.name if dept else "",
        title=jd.title,
        summary=jd.summary,
        responsibilities=jd.responsibilities,
        updated_at=jd.updated_at,
    )


async def list_user_directory(
    session: AsyncSession,
    *,
    include_groups: bool = False,
    visible_group_ids: Sequence[uuid.UUID] | None = None,
) -> list[UserDirectoryItem]:
    rows = await repositories.list_directory(
        session, include_groups=include_groups, visible_group_ids=visible_group_ids
    )
    return [
        UserDirectoryItem(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            role=cast(UserRole, u.role),
            hierarchy_level=u.hierarchy_level,
            department_id=u.department_id,
            department_name=dname,
            job_description_id=u.job_description_id,
            job_title=jtitle,
            manager_id=u.manager_id,
            availability_status=cast(AvailabilityStatus, u.availability_status),
            departure_date=u.departure_date,
            is_volunteer_reviewer=u.is_volunteer_reviewer,
            group_codes=gcodes,
        )
        for u, dname, jtitle, gcodes in rows
    ]


async def get_my_profile(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
) -> UserProfileOut:
    ctx = await fetch_user_with_context(session, user_id=current_user.id)
    if ctx is None:
        raise NotFoundError("Profil utilisateur introuvable.")
    user, dname, jtitle, _groups = ctx
    now = datetime.now(UTC)
    load_7d = await get_user_7d_load(session, user.id, now)
    shield = compute_smoothing_multiplier(
        runtime_config,
        load_7d=load_7d,
        weekly_quota_max=user.weekly_quota_max,
        availability_status=user.availability_status,
        focus_until=user.focus_until,
        now=now,
    )
    skills = await get_profile_skills(session, user.id)
    role = cast(UserRole, user.role)
    focus_cfg = runtime_config.shield_fairness.focus_mode
    cooldown_until = compute_focus_cooldown_until(
        runtime_config,
        current_status=user.availability_status,
        current_focus_until=user.focus_until,
        last_focus_ended_at=user.last_focus_ended_at,
        now=now,
    )
    return UserProfileOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role,
        hierarchy_level=user.hierarchy_level,
        department_id=user.department_id,
        department_name=dname,
        job_title=jtitle,
        availability_status=shield.effective_availability,
        focus_until=shield.focus_until,
        last_focus_ended_at=user.last_focus_ended_at,
        focus_cooldown_until=cooldown_until,
        focus_cooldown_days=focus_cfg.cooldown_days_between_focus,
        max_focus_days_for_role=focus_cfg.max_duration_days_by_role[role],
        default_focus_days=focus_cfg.default_duration_days,
        weekly_quota_max=user.weekly_quota_max,
        is_volunteer_reviewer=user.is_volunteer_reviewer,
        departure_date=user.departure_date,
        group_codes=list(current_user.group_codes),
        shield=shield,
        skills=skills,
    )


async def update_my_availability(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    current_user: AuthenticatedUser,
    payload: AvailabilityUpdateIn,
) -> UserProfileOut:
    user = await session.get(User, current_user.id)
    if user is None:
        raise NotFoundError("Profil introuvable.")
    now = datetime.now(UTC)
    validated_focus_until = validate_focus_window(
        runtime_config,
        role=current_user.role,
        availability_status=payload.availability_status,
        focus_until=payload.focus_until,
        current_status=user.availability_status,
        current_focus_until=user.focus_until,
        last_focus_ended_at=user.last_focus_ended_at,
        now=now,
    )
    was_focus = user.availability_status == "focus"
    prev_focus_until = (
        user.focus_until.astimezone(UTC)
        if user.focus_until is not None and user.focus_until.tzinfo
        else (user.focus_until.replace(tzinfo=UTC) if user.focus_until is not None else None)
    )
    if was_focus and payload.availability_status != "focus":
        user.last_focus_ended_at = min(now, prev_focus_until) if prev_focus_until else now
    elif (
        was_focus
        and payload.availability_status == "focus"
        and prev_focus_until is not None
        and prev_focus_until <= now
    ):
        user.last_focus_ended_at = prev_focus_until

    user.availability_status = payload.availability_status
    user.focus_until = validated_focus_until
    user.weekly_quota_max = payload.weekly_quota_max
    user.is_volunteer_reviewer = payload.is_volunteer_reviewer
    await session.commit()
    return await get_my_profile(session, runtime_config, current_user)


async def _assert_security_groups_exist(
    session: AsyncSession, group_ids: Sequence[uuid.UUID]
) -> None:
    if not group_ids:
        return
    unique = set(group_ids)
    found = await repositories.fetch_existing_security_group_ids(session, list(unique))
    if found != unique:
        raise AppError("Un ou plusieurs groupes d'habilitation sont introuvables.")


async def onboard_user(
    session: AsyncSession,
    runtime_config: RuntimeConfig,
    actor: AuthenticatedUser,
    payload: OnboardUserIn,
) -> UserDirectoryItem:
    dedup_group_ids = list(dict.fromkeys(payload.group_ids))
    assert_can_assign_privileges(
        actor,
        new_role=payload.role,
        new_hierarchy_level=payload.hierarchy_level,
        new_group_ids=dedup_group_ids if payload.group_ids else None,
    )
    await _assert_security_groups_exist(session, dedup_group_ids)

    normalized_email = str(payload.email).lower().strip()
    existing = await session.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise ConflictError("Un collaborateur avec cette adresse e-mail existe déjà.")

    dept = await session.get(Department, payload.department_id)
    if dept is None:
        raise NotFoundError("Département introuvable.")
    if payload.manager_id is not None and await session.get(User, payload.manager_id) is None:
        raise AppError("Manager référent introuvable.")
    jtitle: str | None = None
    if payload.job_description_id is not None:
        jd = await session.get(JobDescription, payload.job_description_id)
        if jd is None:
            raise NotFoundError("Fiche de poste introuvable.")
        jtitle = jd.title

    user = User(
        sso_subject=f"onboard-{uuid.uuid4()}",
        email=normalized_email,
        full_name=payload.full_name.strip(),
        role=payload.role,
        hierarchy_level=payload.hierarchy_level,
        department_id=payload.department_id,
        manager_id=payload.manager_id,
        job_description_id=payload.job_description_id,
        weekly_quota_max=(
            payload.weekly_quota_max or runtime_config.shield_fairness.default_weekly_quota
        ),
        departure_date=payload.departure_date,
        availability_status="open",
        is_active=True,
    )
    session.add(user)
    await session.flush()

    gids = list(dedup_group_ids)
    if not gids:
        default_grp = await session.scalar(
            select(SecurityGroup).where(SecurityGroup.code == "GRP_ALL")
        )
        if default_grp is not None:
            gids = [default_grp.id]
    await repositories.replace_user_groups(session, user.id, gids)
    await session.commit()

    ctx = await fetch_user_with_context(session, user_id=user.id)
    visible_set = None if actor.is_admin else set(actor.group_ids)
    gcodes = (
        sorted(g.code for g in ctx[3] if visible_set is None or g.id in visible_set) if ctx else []
    )
    return UserDirectoryItem(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=cast(UserRole, user.role),
        hierarchy_level=user.hierarchy_level,
        department_id=user.department_id,
        department_name=dept.name,
        job_description_id=user.job_description_id,
        job_title=jtitle,
        manager_id=user.manager_id,
        availability_status="open",
        departure_date=user.departure_date,
        is_volunteer_reviewer=user.is_volunteer_reviewer,
        group_codes=gcodes,
    )


async def update_user_assignment(
    session: AsyncSession,
    actor: AuthenticatedUser,
    user_id: uuid.UUID,
    payload: UserAssignmentUpdateIn,
) -> UserDirectoryItem:
    user = await session.get(User, user_id)
    if user is None:
        raise NotFoundError("Collaborateur introuvable.")

    dedup_group_ids = (
        list(dict.fromkeys(payload.group_ids)) if payload.group_ids is not None else None
    )
    assert_can_assign_privileges(
        actor,
        target_user_id=user.id,
        existing_target_role=cast(UserRole, user.role),
        new_role=payload.role,
        new_hierarchy_level=payload.hierarchy_level,
        new_group_ids=dedup_group_ids,
    )
    if dedup_group_ids is not None:
        await _assert_security_groups_exist(session, dedup_group_ids)

    if payload.department_id is not None:
        if await session.get(Department, payload.department_id) is None:
            raise NotFoundError("Département introuvable.")
        user.department_id = payload.department_id
    if payload.manager_id is not None:
        if payload.manager_id == user.id:
            raise AppError("Un collaborateur ne peut pas être son propre manager.")
        if await session.get(User, payload.manager_id) is None:
            raise AppError("Manager référent introuvable.")
        user.manager_id = payload.manager_id
    if payload.job_description_id is not None:
        if await session.get(JobDescription, payload.job_description_id) is None:
            raise NotFoundError("Fiche de poste introuvable.")
        user.job_description_id = payload.job_description_id
    if payload.role is not None:
        user.role = payload.role
    if payload.hierarchy_level is not None:
        user.hierarchy_level = payload.hierarchy_level
    if payload.clear_departure_date:
        user.departure_date = None
    elif payload.departure_date is not None:
        user.departure_date = payload.departure_date
    if dedup_group_ids is not None:
        if actor.is_admin:
            effective_group_ids = dedup_group_ids
        else:
            # Préserve les habilitations invisibles que le manager ne détient pas
            existing_gids = await repositories.fetch_user_group_ids(session, user.id)
            actor_gset = set(actor.group_ids)
            hidden_existing = [gid for gid in existing_gids if gid not in actor_gset]
            effective_group_ids = list(dict.fromkeys([*dedup_group_ids, *hidden_existing]))
        await repositories.replace_user_groups(session, user.id, effective_group_ids)

    await session.commit()
    ctx = await fetch_user_with_context(session, user_id=user.id)
    assert ctx is not None
    u, dname, jtitle, groups = ctx
    visible_set = None if actor.is_admin else set(actor.group_ids)
    return UserDirectoryItem(
        id=u.id,
        email=u.email,
        full_name=u.full_name,
        role=cast(UserRole, u.role),
        hierarchy_level=u.hierarchy_level,
        department_id=u.department_id,
        department_name=dname,
        job_description_id=u.job_description_id,
        job_title=jtitle,
        manager_id=u.manager_id,
        availability_status=cast(AvailabilityStatus, u.availability_status),
        departure_date=u.departure_date,
        is_volunteer_reviewer=u.is_volunteer_reviewer,
        group_codes=sorted(g.code for g in groups if visible_set is None or g.id in visible_set),
    )


async def build_handover_kit(
    session: AsyncSession,
    viewer: AuthenticatedUser,
    target_user_id: uuid.UUID,
) -> HandoverKitOut:
    """Construit le Kit de passation sous respect strict des ACL du manager lecteur."""
    ctx = await fetch_user_with_context(session, user_id=target_user_id)
    if ctx is None:
        raise NotFoundError("Collaborateur introuvable.")
    target, dname, jtitle, _ = ctx

    skills = await get_profile_skills(session, target.id)
    visible_skills = [s for s in skills if s.is_validated_by_user and not s.is_hidden_by_user]
    skill_ids = [s.skill_id for s in visible_skills]

    raw_inits = await repositories.get_visible_initiatives_for_user(
        session, target.id, viewer.group_ids
    )
    init_map: dict[uuid.UUID, HandoverInitiativeItem] = {}
    for init, role in raw_inits:
        if init.id not in init_map:
            init_map[init.id] = HandoverInitiativeItem(
                id=init.id,
                title=init.title,
                status=init.status,
                visibility=init.visibility,
                roles=[role],
            )
        else:
            init_map[init.id].roles.append(role)

    questions = await repositories.get_referent_questions_for_user(
        session,
        target.id,
        viewer_id=viewer.id,
        viewer_group_ids=viewer.group_ids,
    )
    q_items = [
        HandoverQuestionItem(
            id=q.id,
            question_text=q.question_text,
            status=q.status,
            usefulness_score=q.usefulness_score,
            has_resolution_notes=bool(q.resolution_notes and q.resolution_notes.strip()),
            created_at=q.created_at,
        )
        for q in questions
    ]

    cand_rows = await repositories.get_candidate_successor_skills(
        session, excluded_user_id=target.id, target_skill_ids=skill_ids
    )
    grouped: dict[uuid.UUID, tuple[User, str, str | None, list[str]]] = {}
    for cand, cdname, cjtitle, sname in cand_rows:
        if cand.id not in grouped:
            grouped[cand.id] = (cand, cdname, cjtitle, [sname])
        elif sname not in grouped[cand.id][3]:
            grouped[cand.id][3].append(sname)

    denom = max(1, len(skill_ids))
    suggestions = [
        HandoverSuccessorSuggestion(
            user_id=cand.id,
            full_name=cand.full_name,
            email=cand.email,
            department_name=cdname,
            job_title=cjtitle,
            shared_skills=sorted(shared),
            overlap_ratio=round(len(shared) / denom, 3),
            same_department=(cand.department_id == target.department_id),
        )
        for cand, cdname, cjtitle, shared in grouped.values()
    ]
    suggestions.sort(key=lambda s: (s.overlap_ratio, s.same_department), reverse=True)

    return HandoverKitOut(
        user_id=target.id,
        full_name=target.full_name,
        email=target.email,
        department_name=dname,
        job_title=jtitle,
        departure_date=target.departure_date,
        validated_skills=[s.skill_name for s in visible_skills],
        initiatives=list(init_map.values()),
        recurring_questions=q_items,
        suggested_successors=suggestions[:5],
        generated_at=datetime.now(UTC),
    )
