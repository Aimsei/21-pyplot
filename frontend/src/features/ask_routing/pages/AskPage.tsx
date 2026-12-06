import { useEffect, useMemo, useState } from "react";
import type { SearchLatencyMetrics } from "../../../shared/components/AirGappedBadge";
import { Alert } from "../../../shared/components/Alert";
import { ExpertCard } from "../components/ExpertCard";
import { SearchBar } from "../components/SearchBar";
import { SimilarQuestionsList } from "../components/SimilarQuestionsList";
import { useAskSearch } from "../hooks/useAskSearch";
import type { ExpertRecommendation } from "../../../shared/types/api";

interface AskPageProps {
  onOpenFeedback: () => void;
  onSearchMetrics?: (metrics: SearchLatencyMetrics) => void;
}

export function AskPage({ onOpenFeedback, onSearchMetrics }: AskPageProps) {
  const s = useAskSearch();
  const [showRawScore, setShowRawScore] = useState(false);
  const lastSearchMs = s.lastSearchMs;

  useEffect(() => {
    if (!onSearchMetrics || lastSearchMs == null) return;
    onSearchMetrics({
      lastSearchMs,
      candidatesEvaluated: s.results?.total_candidates_evaluated ?? null,
      questionsAnalyzed: s.results?.similar_questions.length ?? null,
    });
  }, [
    onSearchMetrics,
    lastSearchMs,
    s.results?.total_candidates_evaluated,
    s.results?.similar_questions.length,
  ]);

  // Tri local : score brut (sans bouclier) vs score pondéré (avec bouclier)
  const sortedExperts = useMemo(() => {
    if (!s.results) return [];
    const experts = [...s.results.experts];
    if (showRawScore) {
      experts.sort((a, b) => {
        const rawA = a.breakdown.hybrid_score * a.breakdown.freshness_factor;
        const rawB = b.breakdown.hybrid_score * b.breakdown.freshness_factor;
        return rawB - rawA;
      });
    }
    return experts;
  }, [s.results, showRawScore]);

  // Calcule le déplacement de rang entre les deux vues (positif = monte dans le classement final)
  const rankDelta = useMemo(() => {
    if (!s.results || showRawScore) return new Map<string, number>();
    const apixOrder = s.results.experts.map((e) => e.user_id);
    const rawOrder = [...s.results.experts]
      .sort((a, b) => {
        const rawA = a.breakdown.hybrid_score * a.breakdown.freshness_factor;
        const rawB = b.breakdown.hybrid_score * b.breakdown.freshness_factor;
        return rawB - rawA;
      })
      .map((e) => e.user_id);
    const delta = new Map<string, number>();
    rawOrder.forEach((id, rawIdx) => {
      const apixIdx = apixOrder.indexOf(id);
      if (apixIdx >= 0) {
        delta.set(id, rawIdx - apixIdx);
      }
    });
    return delta;
  }, [s.results, showRawScore]);

  return (
    <div className="stack">
      <header className="honeycomb-bg" style={{ padding: "var(--space-4)", borderRadius: "var(--radius)" }}>
        <h1>J&apos;ai une question / un problème</h1>
        <p className="muted">
          Moteur local de mise en relation humaine (embeddings locaux + recherche lexicale, zéro LLM
          génératif, pre-filtering ACL strict).
        </p>
      </header>

      <SearchBar
        query={s.query}
        onQueryChange={s.setQuery}
        departmentId={s.departmentId}
        onDepartmentChange={s.setDepartmentId}
        jobDescriptionId={s.jobDescriptionId}
        onJobDescriptionChange={s.setJobDescriptionId}
        urgencyLevel={s.urgencyLevel}
        onUrgencyChange={s.setUrgencyLevel}
        urgencyLevels={s.config.urgency_levels}
        urgencyEnabled={s.config.urgency_enabled}
        requireReasonForCritical={s.config.require_reason_for_critical}
        urgencyReason={s.urgencyReason}
        onUrgencyReasonChange={s.setUrgencyReason}
        isTemporary={s.isTemporary}
        onIsTemporaryChange={s.setIsTemporary}
        defaultTempDays={s.config.default_temporary_question_ttl_days}
        includeExpired={s.includeExpired}
        onIncludeExpiredChange={s.setIncludeExpired}
        visibility={s.visibility}
        onVisibilityChange={s.setVisibility}
        restrictedAllowed={s.config.allowed_visibility_levels.includes("restricted")}
        securityGroups={s.securityGroups}
        allowedGroupIds={s.allowedGroupIds}
        onToggleAllowedGroupId={s.toggleAllowedGroupId}
        isPrivateEphemeral={s.isPrivateEphemeral}
        onIsPrivateEphemeralChange={s.setIsPrivateEphemeral}
        departments={s.departments}
        jobDescriptions={s.jobDescriptions}
        loading={s.loading}
        onSubmit={() => void s.runSearch()}
      />

      {s.error ? <Alert tone="error">{s.error}</Alert> : null}
      {s.notice ? (
        <Alert tone="ok">
          <div className="row-between">
            <span>{s.notice}</span>
            <button type="button" onClick={onOpenFeedback}>
              Aller à Mes mises en relation →
            </button>
          </div>
        </Alert>
      ) : null}

      {s.results ? (
        <div className="stack">
          <small className="muted">
            Modèle local : <span className="mono">{s.results.embedding_model}</span> ·{" "}
            {s.results.total_candidates_evaluated} profils évalués
            {lastSearchMs != null ? (
              <> · analysés localement en <span className="mono">{lastSearchMs} ms</span></>
            ) : null}
          </small>

          <SimilarQuestionsList
            questions={s.results.similar_questions}
            onVote={(qid, val) => void s.voteSimilarQuestion(qid, val)}
            onContactReferent={(qid, rid, ch) => void s.contactPastReferent(qid, rid, ch)}
          />

          <section aria-labelledby="experts-heading" className="stack">
            <div className="row-between">
              <h2 id="experts-heading">
                2. Experts recommandés ({sortedExperts.length})
              </h2>
              <div className="score-toggle" role="group" aria-label="Mode d'affichage du score">
                <button
                  type="button"
                  aria-pressed={showRawScore}
                  onClick={() => setShowRawScore(true)}
                >
                  Score brut (sans bouclier)
                </button>
                <button
                  type="button"
                  aria-pressed={!showRawScore}
                  onClick={() => setShowRawScore(false)}
                >
                  Score {s.config.app_title} (équité + rerouting)
                </button>
              </div>
            </div>
            <small className="muted">
              {showRawScore
                ? "Classement par score hybride brut × fraîcheur (sans bouclier anti-sur-sollicitation)."
                : "Classés par score explicable avec lissage anti-sur-sollicitation."}
            </small>

            {sortedExperts.length === 0 ? (
              <p className="card-muted muted">
                Aucun expert ne correspond aux filtres et habilitations actuels.
              </p>
            ) : (
              sortedExperts.map((expert: ExpertRecommendation, index: number) => {
                const delta = rankDelta.get(expert.user_id) ?? 0;
                return (
                  <div key={expert.user_id} className="stack" style={{ gap: "2px" }}>
                    {delta !== 0 ? (
                      <span className={`rank-move ${delta > 0 ? "rank-move-up" : "rank-move-down"}`}>
                        {delta > 0 ? `▲ +${delta} place${delta > 1 ? "s" : ""}` : `▼ −${Math.abs(delta)} place${Math.abs(delta) > 1 ? "s" : ""} (protégée)`}
                      </span>
                    ) : null}
                    <ExpertCard
                      expert={expert}
                      rank={index + 1}
                      isContactOpen={s.activeContactTargetId === expert.user_id}
                      isSolicitationSaved={Boolean(s.createdQuestionByTarget[expert.user_id])}
                      onRequestContact={(uid, ch) => void s.contactExpert(uid, ch)}
                      onToggleContact={() =>
                        s.setActiveContactTargetId(
                          s.activeContactTargetId === expert.user_id ? null : expert.user_id,
                        )
                      }
                    />
                  </div>
                );
              })
            )}
          </section>
        </div>
      ) : null}
    </div>
  );
}
