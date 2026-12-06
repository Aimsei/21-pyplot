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
from app.modules.connectors.services import build_contextualized_contact
from app.modules.embeddings_client.services import EmbeddingsPort
from app.modules.questions_rerouting.repositories import (
    fetch_group_code_map,
    fetch_reroutes_for_questions,
)
from app.modules.questions_rerouting.schemas import (
    QuestionStatus,
    QuestionVisibility,
    SimilarQuestionOut,
)
from app.modules.questions_rerouting.services import (
    compute_rerouting_adjustments,
    format_validity_label,
)
from app.modules.search_matching import repositories
from app.modules.search_matching.schemas import (
    AskSearchIn,
    AskSearchOut,
    ExpertRecommendationOut,
    MatchEvidence,
    ScoreBreakdown,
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
    """Combine score vectoriel dense et score lexical exact (BM25/ts_rank + pg_trgm)."""
    return max(0.0, min(1.0, vector_weight * vector_score + lexical_weight * lexical_score))


def compute_freshness_factor(
    most_recent_at: datetime | None,
    *,
    now: datetime,
    base: float = 0.50,
    decay_weight: float = 0.50,
    lambda_per_year: float = 0.35,
) -> float:
    """Calcule `F_fraicheur = base + decay_weight * exp(-lambda * delta_t_annees)`."""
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
    """Léger amortissement hiérarchique uniquement sur les requêtes génériques (§7.2).

    Désactivable via `runtime.yaml` (`scoring.hierarchy_protection.enabled`).
    Sur un match pointu (`hybrid_score >= generic_query_score_ceiling`), retourne strictement 1.0.
    """
    hp = runtime_config.scoring.hierarchy_protection
    if not hp.enabled:
        return 1.0
    if hybrid_score >= hp.generic_query_score_ceiling:
        return 1.0
    levels_above_ic = max(0, target_hierarchy_level - 3)
    if levels_above_ic == 0:
        return 1.0
    return round(max(0.65, 1.0 - levels_above_ic * hp.penalty_per_level_above), 4)


def _acronym_boost(query_tokens: set[str], synonyms: list[str], name: str) -> float:
    """Booste le score lexical en cas de correspondance exacte d'acronyme métier."""
    if not query_tokens:
        return 0.0
    candidates = {tok.lower() for syn in synonyms for tok in _WORD_RE.findall(syn.lower())}
    candidates.update(tok.lower() for tok in _WORD_RE.findall(name.lower()) if len(tok) >= 3)
    overlap = query_tokens & candidates
    if not overlap:
        return 0.0
    if any(len(tok) >= 3 and tok in {s.lower() for s in synonyms} for tok in overlap):
        return 0.92
    return min(0.85, 0.45 * len(overlap))


async def ask_search(
    session: AsyncSession,
    embeddings: EmbeddingsPort,
    runtime_config: RuntimeConfig,
    viewer: AuthenticatedUser,
    payload: AskSearchIn,
    *,
    embedding_model_name: str,
) -> AskSearchOut:
    """Exécute la recherche en 2 temps : questions passées puis experts explicables."""
    now = datetime.now(UTC)
    query_clean = payload.query.strip()
    query_vec = await embeddings.embed_one(query_clean, input_type="query")
    query_tokens = {tok for tok in _WORD_RE.findall(query_clean.lower()) if len(tok) >= 2}

    hw = runtime_config.scoring.hybrid_weights
    sw = runtime_config.scoring.source_weights
    fw = runtime_config.scoring.freshness
    qcfg = runtime_config.questions

    # === TEMPS 1 : Questions similaires passées + signaux de rerouting ===
    raw_q_matches = await repositories.search_similar_questions(
        session,
        query_vector=query_vec,
        query_text=query_clean,
        viewer_id=viewer.id,
        viewer_group_ids=viewer.group_ids,
        include_expired=True,
        limit=25,
    )
    q_ids = [m.question.id for m in raw_q_matches]
    reroutes_by_q = await fetch_reroutes_for_questions(session, q_ids)
    has_restricted_q = any(m.question.visibility == "restricted" for m in raw_q_matches)
    q_group_map = await fetch_group_code_map(session) if has_restricted_q else {}

    similar_questions: list[SimilarQuestionOut] = []
    reroute_signal_inputs: list[
        tuple[uuid.UUID, float, uuid.UUID | None, str, list[uuid.UUID]]
    ] = []

    for qm in raw_q_matches:
        q = qm.question
        hyb = compute_hybrid_score(
            qm.vector_score,
            qm.lexical_score,
            vector_weight=hw.vector,
            lexical_weight=hw.lexical,
        )
        steps = reroutes_by_q.get(q.id, [])
        from_uids = [s.from_user_id for s in steps]
        is_exp = q.is_expired or (q.expires_at is not None and q.expires_at <= now)

        if not is_exp:
            reroute_signal_inputs.append((q.id, hyb, q.final_referent_id, q.status, from_uids))

        if hyb < qcfg.similarity_threshold:
            continue
        if is_exp and not payload.include_expired_questions:
            continue

        usefulness_boost = max(0, q.usefulness_score) * qcfg.usefulness_boost_weight
        expiry_penalty = 0.75 if is_exp else 1.0
        ranking_score = round((hyb + min(0.25, usefulness_boost)) * expiry_penalty, 4)

        contact = None
        if qm.final_ref_name and qm.final_ref_email:
            contact = build_contextualized_contact(
                runtime_config,
                target_name=qm.final_ref_name,
                target_email=qm.final_ref_email,
                requester_name=viewer.full_name,
                question_text=query_clean,
                urgency_level=payload.urgency_level,
                proof_labels=[
                    f"Référent sur une question similaire du {q.created_at.strftime('%d/%m/%Y')}"
                ],
            )

        similar_questions.append(
            SimilarQuestionOut(
                id=q.id,
                question_text=q.question_text,
                status=cast(QuestionStatus, q.status),
                similarity_score=round(hyb, 4),
                vector_score=round(qm.vector_score, 4),
                lexical_score=round(qm.lexical_score, 4),
                ranking_score=ranking_score,
                usefulness_score=q.usefulness_score,
                my_vote=qm.my_vote,
                is_temporary=q.is_temporary,
                expires_at=q.expires_at,
                is_expired=is_exp,
                visibility=cast(QuestionVisibility, q.visibility),
                allowed_group_codes=(
                    [q_group_map[gid] for gid in q.allowed_group_ids if gid in q_group_map]
                    if q.visibility == "restricted"
                    else []
                ),
                is_private_ephemeral=q.is_private_ephemeral,
                validity_label=format_validity_label(
                    is_temporary=q.is_temporary,
                    is_expired=is_exp,
                    expires_at=q.expires_at,
                    now=now,
                ),
                resolution_notes=q.resolution_notes,
                resolution_links=list(q.resolution_links),
                resolution_attachment_ref=q.resolution_attachment_ref,
                final_referent_id=q.final_referent_id,
                final_referent_name=qm.final_ref_name,
                final_referent_job_title=qm.final_ref_job_title,
                final_referent_department=qm.final_ref_dept_name,
                reroute_count=len(steps),
                created_at=q.created_at,
                contact=contact,
            )
        )

    similar_questions.sort(key=lambda item: item.ranking_score, reverse=True)
    similar_questions = similar_questions[: qcfg.max_similar_questions]

    # === TEMPS 2 : Experts recommandés (ACL pre-filtering strict + double requête séparée) ===
    candidates = await repositories.list_candidate_users(
        session,
        department_id=payload.department_id,
        job_description_id=payload.job_description_id,
        exclude_user_id=viewer.id,
    )
    cand_ids = [c.user.id for c in candidates]

    pub_init_rows = await repositories.score_public_initiatives(
        session,
        query_vector=query_vec,
        query_text=query_clean,
        candidate_ids=cand_ids,
    )
    priv_init_rows = await repositories.score_private_initiatives(
        session,
        query_vector=query_vec,
        query_text=query_clean,
        viewer_group_ids=viewer.group_ids,
        candidate_ids=cand_ids,
    )
    skill_rows = await repositories.score_validated_skills(
        session,
        query_vector=query_vec,
        query_text=query_clean,
        candidate_ids=cand_ids,
    )
    job_rows = await repositories.score_job_descriptions(
        session,
        query_vector=query_vec,
        query_text=query_clean,
        candidate_ids=cand_ids,
    )
    loads_7d = await get_rolling_7d_loads(session, cand_ids, now)
    reroute_adjustments = compute_rerouting_adjustments(runtime_config, reroute_signal_inputs)

    # Agréger initiatives par (user_id, initiative_id) en prenant le meilleur score autorisé
    init_best_pair: dict[
        tuple[uuid.UUID, uuid.UUID], tuple[repositories.InitiativeMatchRow, float]
    ] = {}
    for row in (*pub_init_rows, *priv_init_rows):
        hyb = compute_hybrid_score(
            row.vector_score,
            row.lexical_score,
            vector_weight=hw.vector,
            lexical_weight=hw.lexical,
        )
        if row.status == "archived":
            hyb *= 0.80
        key = (row.user_id, row.initiative_id)
        if key not in init_best_pair or hyb > init_best_pair[key][1]:
            init_best_pair[key] = (row, hyb)

    inits_by_user: dict[uuid.UUID, list[tuple[repositories.InitiativeMatchRow, float]]] = {}
    for (uid, _iid), pair in init_best_pair.items():
        inits_by_user.setdefault(uid, []).append(pair)

    skills_by_user: dict[uuid.UUID, list[tuple[repositories.SkillMatchRow, float, float]]] = {}
    for srow in skill_rows:
        boosted_lex = max(
            srow.lexical_score,
            _acronym_boost(query_tokens, srow.synonyms, srow.skill_name),
        )
        hyb = compute_hybrid_score(
            srow.vector_score,
            boosted_lex,
            vector_weight=hw.vector,
            lexical_weight=hw.lexical,
        )
        # Légère modulation par niveau de maîtrise [0.85 .. 1.0]
        prof_mult = 0.82 + 0.036 * srow.proficiency_level
        skills_by_user.setdefault(srow.user_id, []).append(
            (srow, min(1.0, hyb * prof_mult), boosted_lex)
        )

    job_by_user: dict[uuid.UUID, tuple[repositories.JobMatchRow, float]] = {}
    for jrow in job_rows:
        hyb = compute_hybrid_score(
            jrow.vector_score,
            jrow.lexical_score,
            vector_weight=hw.vector,
            lexical_weight=hw.lexical,
        )
        job_by_user[jrow.user_id] = (jrow, hyb)

    recommendations: list[ExpertRecommendationOut] = []
    for cand in candidates:
        u = cand.user
        u_inits = sorted(inits_by_user.get(u.id, []), key=lambda x: x[1], reverse=True)
        u_skills = sorted(skills_by_user.get(u.id, []), key=lambda x: x[1], reverse=True)
        u_job = job_by_user.get(u.id)

        init_score = u_inits[0][1] if u_inits else 0.0
        if len(u_inits) > 1:
            init_score = min(1.0, init_score * 0.85 + u_inits[1][1] * 0.15)

        skill_score = u_skills[0][1] if u_skills else 0.0
        if len(u_skills) > 1:
            skill_score = min(1.0, skill_score * 0.80 + u_skills[1][1] * 0.20)

        job_score = u_job[1] if u_job else 0.0

        w_init = sw.initiatives * init_score
        w_skill = sw.skills * skill_score
        w_job = sw.job_description * job_score
        raw_weighted = w_init + w_skill + w_job
        # Si aucun projet visible n'est rattaché au profil (nouvel arrivant, rôle transverse
        # ou projets exclusivement classifiés), on renormalise partiellement sur les sources
        # disponibles sans jamais consulter les projets restreints (zéro fuite d'existence).
        if not u_inits and (u_skills or u_job is not None):
            active_denom = max(0.58, sw.skills + sw.job_description + 0.08)
            hybrid_total = round(min(1.0, raw_weighted / active_denom), 4)
        else:
            hybrid_total = round(raw_weighted, 4)

        reroute_bonus, reroute_reasons = reroute_adjustments.get(u.id, (0.0, []))
        base_plus_reroute = max(0.0, hybrid_total + reroute_bonus)

        # Fraîcheur calculée à partir du signal pertinent le plus récent
        fresh_dates: list[datetime] = []
        if u_inits and u_inits[0][1] >= 0.15:
            fresh_dates.append(u_inits[0][0].updated_at)
        if u_skills and u_skills[0][1] >= 0.15:
            fresh_dates.append(u_skills[0][0].last_practiced_at)
        if not fresh_dates and u_job is not None:
            fresh_dates.append(u_job[0].updated_at)
        most_recent = max(fresh_dates) if fresh_dates else None
        freshness = compute_freshness_factor(
            most_recent,
            now=now,
            base=fw.base,
            decay_weight=fw.decay_weight,
            lambda_per_year=fw.lambda_per_year,
        )

        urg_check = check_urgency_permission(
            runtime_config,
            requester_role=viewer.role,
            requester_level=viewer.hierarchy_level,
            target_level=u.hierarchy_level,
            urgency_level=payload.urgency_level,
        )
        shield = compute_smoothing_multiplier(
            runtime_config,
            load_7d=loads_7d.get(u.id, 0),
            weekly_quota_max=u.weekly_quota_max,
            availability_status=u.availability_status,
            focus_until=u.focus_until,
            urgency_level=payload.urgency_level,
            urgency_allowed=urg_check.allowed,
            now=now,
        )
        hierarchy_factor = compute_hierarchy_factor(
            runtime_config,
            target_hierarchy_level=u.hierarchy_level,
            hybrid_score=hybrid_total,
        )

        final_score = round(
            base_plus_reroute * freshness * shield.combined_multiplier * hierarchy_factor, 4
        )
        if final_score <= 0.02 and reroute_bonus <= 0.0:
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
        for srow, sscore, slex in u_skills[:3]:
            if sscore >= 0.15:
                evidence.append(
                    MatchEvidence(
                        source="skill",
                        label=srow.skill_name,
                        detail=f"Niveau {srow.proficiency_level}/5 · Validée",
                        score=round(sscore, 4),
                        vector_score=round(srow.vector_score, 4),
                        lexical_score=round(slex, 4),
                        entity_id=srow.skill_id,
                    )
                )
        if u_job is not None and u_job[1] >= 0.12:
            evidence.append(
                MatchEvidence(
                    source="job_description",
                    label=u_job[0].job_title,
                    detail="Fiche de poste",
                    score=round(u_job[1], 4),
                    vector_score=round(u_job[0].vector_score, 4),
                    lexical_score=round(u_job[0].lexical_score, 4),
                    entity_id=u_job[0].job_id,
                )
            )
        for rreason in reroute_reasons[:2]:
            evidence.append(
                MatchEvidence(
                    source="rerouting",
                    label="Historique de rerouting",
                    detail=rreason,
                    score=reroute_bonus,
                )
            )

        proof_labels = [ev.label for ev in evidence if ev.source != "rerouting"][:3]
        contact = build_contextualized_contact(
            runtime_config,
            target_name=u.full_name,
            target_email=u.email,
            requester_name=viewer.full_name,
            question_text=query_clean,
            urgency_level=payload.urgency_level if urg_check.allowed else "normal",
            proof_labels=proof_labels,
        )

        formula_summary = (
            f"({hybrid_total:.3f} + {reroute_bonus:+.3f}) × fraîcheur {freshness:.2f} "
            f"× lissage {shield.combined_multiplier:.2f}"
            + (f" × hiérarchie {hierarchy_factor:.2f}" if hierarchy_factor < 1.0 else "")
            + f" = {final_score:.3f}"
        )

        recommendations.append(
            ExpertRecommendationOut(
                user_id=u.id,
                full_name=u.full_name,
                email=u.email,
                role=cast(UserRole, u.role),
                hierarchy_level=u.hierarchy_level,
                department_id=u.department_id,
                department_name=cand.department_name,
                job_description_id=u.job_description_id,
                job_title=cand.job_title,
                is_volunteer_reviewer=u.is_volunteer_reviewer,
                score=final_score,
                breakdown=ScoreBreakdown(
                    final_score=final_score,
                    hybrid_score=hybrid_total,
                    initiatives_score=round(init_score, 4),
                    skills_score=round(skill_score, 4),
                    job_description_score=round(job_score, 4),
                    weighted_initiatives=round(w_init, 4),
                    weighted_skills=round(w_skill, 4),
                    weighted_job_description=round(w_job, 4),
                    rerouting_bonus=reroute_bonus,
                    freshness_factor=freshness,
                    smoothing_factor=shield.combined_multiplier,
                    hierarchy_factor=hierarchy_factor,
                    formula_summary=formula_summary,
                ),
                shield=shield,
                urgency_check=urg_check,
                evidence=evidence,
                contact=contact,
            )
        )

    recommendations.sort(key=lambda rec: rec.score, reverse=True)
    return AskSearchOut(
        query=query_clean,
        urgency_level=payload.urgency_level,
        similar_questions=similar_questions,
        experts=recommendations[: runtime_config.scoring.max_expert_results],
        embedding_model=embedding_model_name,
        total_candidates_evaluated=len(candidates),
    )
