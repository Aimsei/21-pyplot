"""Orchestrateur de recherche hybride en 2 temps et moteur de scoring boîte blanche.

Formule déterministe :
  S_expert(q, u) = max(0, S_hybride(q, u) + B_rerouting(q, u))
                   * F_fraicheur(u, q) * F_lissage(u) * F_hierarchie(u, q)
"""

from __future__ import annotations

import math
import re
import uuid
from datetime import UTC, datetime
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_runtime import RuntimeConfig, UserRole
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.auth_acl.services import check_urgency_permission
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.search_matching import repositories
from app.modules.search_matching.schemas import (
    AskSearchIn,
    AskSearchOut,
    ExpertRecommendationOut,
    MatchEvidence,
    ScoreBreakdown,
    ShieldInfo,
    SimilarQuestionOut,
)
from app.modules.shield_fairness.repositories import get_rolling_7d_loads
from app.modules.shield_fairness.services import compute_smoothing_multiplier

_WORD_RE = re.compile(r"[a-z0-9]+(?:[-_.][a-z0-9]+)*")


def compute_hybrid_score(
    vector_score: float,
    lexical_score: float,
    *,
    vector_weight: float = 0.65,
    lexical_weight: float = 0.35,
) -> float:
    """Combine score vectoriel dense et score lexical (tsvector/pg_trgm)."""
    return max(0.0, min(1.0, vector_weight * vector_score + lexical_weight * lexical_score))


def compute_freshness_factor(
    most_recent_at: datetime | None,
    *,
    now: datetime,
    base: float = 0.50,
    decay_weight: float = 0.50,
    lambda_per_year: float = 0.35,
) -> float:
    """F_fraicheur = base + decay_weight * exp(-lambda * delta_t_annees)."""
    if most_recent_at is None:
        return round(base + decay_weight * 0.5, 4)
    ts = most_recent_at if most_recent_at.tzinfo else most_recent_at.replace(tzinfo=UTC)
    delta_days = max(0.0, (now - ts).total_seconds() / 86400.0)
    delta_years = delta_days / 365.25
    val = base + decay_weight * math.exp(-lambda_per_year * delta_years)
    return round(max(base, min(1.0, val)), 4)


def compute_hierarchy_factor(
    runtime_config: RuntimeConfig,
    *,
    target_hierarchy_level: int,
    hybrid_score: float,
) -> float:
    """Léger amortissement hiérarchique uniquement sur les requêtes génériques."""
    hp = runtime_config.scoring.hierarchy_protection
    if not hp.enabled:
        return 1.0
    if hybrid_score >= hp.generic_query_score_ceiling:
        return 1.0
    levels_above_ic = max(0, target_hierarchy_level - 3)
    if levels_above_ic == 0:
        return 1.0
    return round(max(0.65, 1.0 - levels_above_ic * hp.penalty_per_level_above), 4)


async def ask_search(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    payload: AskSearchIn,
    *,
    embedding_model_name: str,
) -> AskSearchOut:
    """Recherche en 2 temps : questions similaires puis experts explicables."""
    now = datetime.now(UTC)
    query_clean = payload.query.strip()
    query_vec = await embeddings.embed_one(query_clean, input_type="query")

    hw = runtime_config.scoring.hybrid_weights
    sw = runtime_config.scoring.source_weights
    fw = runtime_config.scoring.freshness
    qcfg = runtime_config.questions

    # === TEMPS 1 : Questions similaires ===
    raw_q = await repositories.search_similar_questions(
        session,
        query_vector=query_vec,
        query_text=query_clean,
    )
    similar_questions: list[SimilarQuestionOut] = []
    for qid, qtext, vscore, lscore, usefulness, is_temp, expires_at, created_at in raw_q:
        hyb = compute_hybrid_score(
            vscore, lscore, vector_weight=hw.vector, lexical_weight=hw.lexical
        )
        if hyb < qcfg.similarity_threshold:
            continue
        is_exp = expires_at is not None and expires_at <= now
        if is_exp and not payload.include_expired_questions:
            continue
        ranking = round(hyb * (0.75 if is_exp else 1.0), 4)
        similar_questions.append(
            SimilarQuestionOut(
                id=qid,
                question_text=qtext,
                status="open",
                similarity_score=round(hyb, 4),
                vector_score=round(vscore, 4),
                lexical_score=round(lscore, 4),
                ranking_score=ranking,
                usefulness_score=usefulness,
                is_temporary=is_temp,
                expires_at=expires_at,
                is_expired=is_exp,
                validity_label="Expirée" if is_exp else "Valide",
                created_at=created_at,
            )
        )
    similar_questions.sort(key=lambda q: q.ranking_score, reverse=True)
    similar_questions = similar_questions[: qcfg.max_similar_questions]

    # === TEMPS 2 : Experts (ACL pre-filtering strict, double requête séparée) ===
    candidates = await repositories.list_candidate_users(
        session,
        department_id=payload.department_id,
        job_description_id=payload.job_description_id,
        exclude_user_id=viewer.id,
    )
    cand_ids = [c.user.id for c in candidates]

    pub_rows = await repositories.score_public_initiatives(
        session, query_vector=query_vec, query_text=query_clean, candidate_ids=cand_ids
    )
    priv_rows = await repositories.score_private_initiatives(
        session,
        query_vector=query_vec,
        query_text=query_clean,
        viewer_group_ids=viewer.group_ids,
        candidate_ids=cand_ids,
    )
    skill_rows = await repositories.score_validated_skills(
        session, query_vector=query_vec, query_text=query_clean, candidate_ids=cand_ids
    )
    job_rows = await repositories.score_job_descriptions(
        session, query_vector=query_vec, query_text=query_clean, candidate_ids=cand_ids
    )
    loads_7d = await get_rolling_7d_loads(session, cand_ids, now)

    # Agréger par utilisateur
    inits_by_user: dict[uuid.UUID, list[tuple[repositories.InitiativeMatchRow, float]]] = {}
    for row in (*pub_rows, *priv_rows):
        hyb = compute_hybrid_score(
            row.vector_score, row.lexical_score, vector_weight=hw.vector, lexical_weight=hw.lexical
        )
        if row.status == "archived":
            hyb *= 0.80
        inits_by_user.setdefault(row.user_id, []).append((row, hyb))

    skills_by_user: dict[uuid.UUID, list[tuple[repositories.SkillMatchRow, float]]] = {}
    for srow in skill_rows:
        hyb = compute_hybrid_score(
            srow.vector_score,
            srow.lexical_score,
            vector_weight=hw.vector,
            lexical_weight=hw.lexical,
        )
        prof_mult = 0.82 + 0.036 * srow.proficiency_level
        skills_by_user.setdefault(srow.user_id, []).append((srow, min(1.0, hyb * prof_mult)))

    job_by_user = {j.user_id: j for j in job_rows}

    recommendations: list[ExpertRecommendationOut] = []
    for cand in candidates:
        u = cand.user
        u_inits = sorted(inits_by_user.get(u.id, []), key=lambda x: x[1], reverse=True)
        u_skills = sorted(skills_by_user.get(u.id, []), key=lambda x: x[1], reverse=True)
        u_job_row = job_by_user.get(u.id)
        u_job = (
            compute_hybrid_score(
                u_job_row.vector_score,
                u_job_row.lexical_score,
                vector_weight=hw.vector,
                lexical_weight=hw.lexical,
            )
            if u_job_row
            else 0.0
        )

        init_score = u_inits[0][1] if u_inits else 0.0
        if len(u_inits) > 1:
            init_score = min(1.0, init_score * 0.85 + u_inits[1][1] * 0.15)
        skill_score = u_skills[0][1] if u_skills else 0.0
        if len(u_skills) > 1:
            skill_score = min(1.0, skill_score * 0.80 + u_skills[1][1] * 0.20)

        raw = sw.initiatives * init_score + sw.skills * skill_score + sw.job_description * u_job
        if not u_inits and (u_skills or u_job_row is not None):
            denom = max(0.58, sw.skills + sw.job_description + 0.08)
            hybrid_total = round(min(1.0, raw / denom), 4)
        else:
            hybrid_total = round(raw, 4)

        fresh_dates = [
            d
            for d in (
                u_inits[0][0].updated_at if u_inits and u_inits[0][1] >= 0.15 else None,
                u_skills[0][0].last_practiced_at if u_skills and u_skills[0][1] >= 0.15 else None,
                u_job_row.updated_at if not u_inits and not u_skills and u_job_row else None,
            )
            if d is not None
        ]
        freshness = compute_freshness_factor(
            max(fresh_dates) if fresh_dates else None,
            now=now,
            base=fw.base,
            decay_weight=fw.decay_weight,
            lambda_per_year=fw.lambda_per_year,
        )

        urg = check_urgency_permission(
            runtime_config,
            requester_role=cast(UserRole, viewer.role),
            requester_level=viewer.hierarchy_level,
            target_level=u.hierarchy_level,
            urgency_level=payload.urgency_level,
            urgency_reason=payload.urgency_reason,
            require_reason_check=True,
        )
        shield = compute_smoothing_multiplier(
            runtime_config,
            load_7d=loads_7d.get(u.id, 0),
            weekly_quota_max=u.weekly_quota_max,
            availability_status=u.availability_status,
            focus_until=u.focus_until,
            urgency_level=payload.urgency_level,
            urgency_allowed=urg.allowed,
            now=now,
        )
        hier = compute_hierarchy_factor(
            runtime_config, target_hierarchy_level=u.hierarchy_level, hybrid_score=hybrid_total
        )
        final = round(hybrid_total * freshness * shield.combined_multiplier * hier, 4)
        if final <= 0.02:
            continue

        evidence: list[MatchEvidence] = []
        for irow, iscore in u_inits[:2]:
            if iscore >= 0.15:
                evidence.append(
                    MatchEvidence(
                        source="initiative",
                        label=irow.title,
                        detail=f"Rôle : {irow.member_role} · Statut : {irow.status}",
                        score=round(iscore, 4),
                        vector_score=round(irow.vector_score, 4),
                        lexical_score=round(irow.lexical_score, 4),
                        entity_id=irow.initiative_id,
                        status=irow.status,
                        visibility=irow.visibility,
                    )
                )
        for srow, sscore in u_skills[:3]:
            if sscore >= 0.15:
                evidence.append(
                    MatchEvidence(
                        source="skill",
                        label=srow.skill_name,
                        detail=f"Niveau {srow.proficiency_level}/5 · Validée",
                        score=round(sscore, 4),
                        vector_score=round(srow.vector_score, 4),
                        lexical_score=round(srow.lexical_score, 4),
                        entity_id=srow.skill_id,
                    )
                )
        if u_job_row is not None and u_job >= 0.12:
            evidence.append(
                MatchEvidence(
                    source="job_description",
                    label=u_job_row.job_title,
                    detail="Fiche de poste",
                    score=round(u_job, 4),
                    vector_score=round(u_job_row.vector_score, 4),
                    lexical_score=round(u_job_row.lexical_score, 4),
                    entity_id=u_job_row.job_id,
                )
            )

        formula = (
            f"{hybrid_total:.3f} × fraîcheur {freshness:.2f} "
            f"× lissage {shield.combined_multiplier:.2f}"
            + (f" × hiérarchie {hier:.2f}" if hier < 1.0 else "")
            + f" = {final:.3f}"
        )
        recommendations.append(
            ExpertRecommendationOut(
                user_id=u.id,
                full_name=u.full_name,
                email=u.email,
                role=u.role,
                hierarchy_level=u.hierarchy_level,
                department_id=u.department_id,
                department_name=cand.department_name,
                job_title=cand.job_title,
                score=final,
                breakdown=ScoreBreakdown(
                    final_score=final,
                    hybrid_score=hybrid_total,
                    initiatives_score=round(init_score, 4),
                    skills_score=round(skill_score, 4),
                    job_description_score=round(u_job, 4),
                    weighted_initiatives=round(sw.initiatives * init_score, 4),
                    weighted_skills=round(sw.skills * skill_score, 4),
                    weighted_job_description=round(sw.job_description * u_job, 4),
                    rerouting_bonus=0.0,
                    freshness_factor=freshness,
                    smoothing_factor=shield.combined_multiplier,
                    hierarchy_factor=hier,
                    formula_summary=formula,
                ),
                shield=ShieldInfo(
                    combined_multiplier=shield.combined_multiplier,
                    load_7d=shield.load_7d,
                    weekly_quota_max=shield.weekly_quota_max,
                    is_high_load=shield.is_high_load,
                    is_focus=shield.is_focus,
                    is_urgency_only=shield.is_urgency_only,
                    labels=shield.labels,
                ),
                urgency_allowed=urg.allowed,
                evidence=evidence,
            )
        )

    recommendations.sort(key=lambda r: r.score, reverse=True)
    return AskSearchOut(
        query=query_clean,
        urgency_level=payload.urgency_level,
        similar_questions=similar_questions,
        experts=recommendations[: runtime_config.scoring.max_expert_results],
        embedding_model=embedding_model_name,
        total_candidates_evaluated=len(candidates),
    )
