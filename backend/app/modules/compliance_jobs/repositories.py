"""Requêtes SQL des tâches de conformité RGPD/CSE, maintenance et agrégation Phase 3."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import case, func, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.compliance_jobs.models import DepartmentFlowAggregate
from app.modules.identity_org.models import Department, User
from app.modules.initiatives.models import Initiative
from app.modules.questions_rerouting.models import Question, QuestionReroute
from app.modules.shield_fairness.models import Solicitation
from app.modules.skills_profile.models import Skill


async def purge_nominative_solicitations(
    session: AsyncSession, *, ttl_days: int, now: datetime
) -> tuple[int, datetime]:
    """Anonymise `requester_id`, `target_user_id` et `urgency_reason` au-delà du TTL RGPD."""
    cutoff = now - timedelta(days=ttl_days)
    stmt = (
        update(Solicitation)
        .where(
            Solicitation.anonymized_at.is_(None),
            Solicitation.created_at < cutoff,
        )
        .values(
            requester_id=None,
            target_user_id=None,
            urgency_reason=None,
            anonymized_at=now,
        )
        .returning(Solicitation.id)
    )
    purged_ids = list((await session.scalars(stmt)).all())
    return len(purged_ids), cutoff


async def reset_expired_focus_modes(session: AsyncSession, *, now: datetime) -> int:
    stmt = (
        update(User)
        .where(
            User.availability_status == "focus",
            User.focus_until.is_not(None),
            User.focus_until <= now,
        )
        .values(
            availability_status="open",
            last_focus_ended_at=func.coalesce(User.focus_until, now),
            focus_until=None,
        )
        .returning(User.id)
    )
    return len(list((await session.scalars(stmt)).all()))


async def mark_expired_temporary_questions(session: AsyncSession, *, now: datetime) -> int:
    stmt = (
        update(Question)
        .where(
            Question.is_temporary.is_(True),
            Question.is_expired.is_(False),
            Question.expires_at.is_not(None),
            Question.expires_at <= now,
        )
        .values(is_expired=True)
        .returning(Question.id)
    )
    return len(list((await session.scalars(stmt)).all()))


async def rebuild_department_flow_aggregates(session: AsyncSession, *, now: datetime) -> int:
    """Agrège les flux anonymisés inter-départements par semaine (préparation Phase 3)."""
    week_expr = func.date_trunc("week", Solicitation.created_at).cast(
        DepartmentFlowAggregate.period_week.type
    )
    agg_stmt = select(
        week_expr.label("period_week"),
        Solicitation.requester_department_id,
        Solicitation.target_department_id,
        Solicitation.primary_skill_id,
        func.count(Solicitation.id).label("total"),
        func.sum(case((Solicitation.status == "resolved", 1), else_=0)).label("resolved"),
        func.sum(case((Solicitation.status == "rerouted", 1), else_=0)).label("rerouted"),
    ).group_by(
        week_expr,
        Solicitation.requester_department_id,
        Solicitation.target_department_id,
        Solicitation.primary_skill_id,
    )
    rows = (await session.execute(agg_stmt)).all()
    count = 0
    for period_week, src_dept, tgt_dept, skill_id, total, resolved, rerouted in rows:
        if skill_id is None:
            existing = await session.scalar(
                select(DepartmentFlowAggregate).where(
                    DepartmentFlowAggregate.period_week == period_week,
                    DepartmentFlowAggregate.source_department_id == src_dept,
                    DepartmentFlowAggregate.target_department_id == tgt_dept,
                    DepartmentFlowAggregate.skill_id.is_(None),
                )
            )
            if existing is None:
                session.add(
                    DepartmentFlowAggregate(
                        period_week=period_week,
                        source_department_id=src_dept,
                        target_department_id=tgt_dept,
                        skill_id=None,
                        solicitation_count=int(total),
                        resolved_count=int(resolved or 0),
                        rerouted_count=int(rerouted or 0),
                        computed_at=now,
                    )
                )
            else:
                existing.solicitation_count = int(total)
                existing.resolved_count = int(resolved or 0)
                existing.rerouted_count = int(rerouted or 0)
                existing.computed_at = now
        else:
            ins = pg_insert(DepartmentFlowAggregate).values(
                period_week=period_week,
                source_department_id=src_dept,
                target_department_id=tgt_dept,
                skill_id=skill_id,
                solicitation_count=int(total),
                resolved_count=int(resolved or 0),
                rerouted_count=int(rerouted or 0),
                computed_at=now,
            )
            ins = ins.on_conflict_do_update(
                constraint="uq_dept_flow_week_pair_skill",
                set_={
                    "solicitation_count": int(total),
                    "resolved_count": int(resolved or 0),
                    "rerouted_count": int(rerouted or 0),
                    "computed_at": now,
                },
            )
            await session.execute(ins)
        count += 1
    return count


async def check_pgvector_enabled(session: AsyncSession) -> bool:
    val = await session.scalar(
        text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")
    )
    return bool(val)


async def collect_totals(
    session: AsyncSession, *, ttl_days: int, now: datetime
) -> tuple[dict[str, int], int, int]:
    cutoff = now - timedelta(days=ttl_days)
    users_cnt = int((await session.scalar(select(func.count(User.id)))) or 0)
    depts_cnt = int((await session.scalar(select(func.count(Department.id)))) or 0)
    skills_cnt = int((await session.scalar(select(func.count(Skill.id)))) or 0)
    inits_cnt = int((await session.scalar(select(func.count(Initiative.id)))) or 0)
    q_cnt = int((await session.scalar(select(func.count(Question.id)))) or 0)
    reroutes_cnt = int((await session.scalar(select(func.count(QuestionReroute.id)))) or 0)
    sol_total = int((await session.scalar(select(func.count(Solicitation.id)))) or 0)
    pending_purge = int(
        (
            await session.scalar(
                select(func.count(Solicitation.id)).where(
                    Solicitation.anonymized_at.is_(None),
                    Solicitation.created_at < cutoff,
                )
            )
        )
        or 0
    )
    anonymized = int(
        (
            await session.scalar(
                select(func.count(Solicitation.id)).where(Solicitation.anonymized_at.is_not(None))
            )
        )
        or 0
    )
    return (
        {
            "active_users": users_cnt,
            "departments": depts_cnt,
            "skills": skills_cnt,
            "initiatives_total": inits_cnt,
            "questions_total": q_cnt,
            "reroutes_total": reroutes_cnt,
            "solicitations_total": sol_total,
        },
        pending_purge,
        anonymized,
    )


async def list_recent_department_flows(
    session: AsyncSession, limit: int = 20
) -> list[tuple[DepartmentFlowAggregate, str, str, str | None]]:
    src = aliased(Department)
    tgt = aliased(Department)
    stmt = (
        select(DepartmentFlowAggregate, src.name, tgt.name, Skill.name)
        .join(src, src.id == DepartmentFlowAggregate.source_department_id)
        .join(tgt, tgt.id == DepartmentFlowAggregate.target_department_id)
        .outerjoin(Skill, Skill.id == DepartmentFlowAggregate.skill_id)
        .order_by(
            DepartmentFlowAggregate.period_week.desc(),
            DepartmentFlowAggregate.solicitation_count.desc(),
        )
        .limit(limit)
    )
    return [(r[0], r[1], r[2], r[3]) for r in (await session.execute(stmt)).all()]
