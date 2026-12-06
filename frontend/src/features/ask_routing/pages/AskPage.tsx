import { Alert } from "../../../shared/components/Alert";
import { ExpertCard } from "../components/ExpertCard";
import { SearchBar } from "../components/SearchBar";
import { SimilarQuestionsList } from "../components/SimilarQuestionsList";
import { useAskSearch } from "../hooks/useAskSearch";

interface AskPageProps {
  onOpenFeedback: () => void;
}

export function AskPage({ onOpenFeedback }: AskPageProps) {
  const s = useAskSearch();

  return (
    <div className="stack">
      <header>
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
          </small>

          <SimilarQuestionsList
            questions={s.results.similar_questions}
            onVote={(qid, val) => void s.voteSimilarQuestion(qid, val)}
            onContactReferent={(qid, rid, ch) => void s.contactPastReferent(qid, rid, ch)}
          />

          <section aria-labelledby="experts-heading" className="stack">
            <div className="row-between">
              <h2 id="experts-heading">
                2. Experts recommandés ({s.results.experts.length})
              </h2>
              <small className="muted">
                Classés par score explicable avec lissage anti-sur-sollicitation.
              </small>
            </div>

            {s.results.experts.length === 0 ? (
              <p className="card-muted muted">
                Aucun expert ne correspond aux filtres et habilitations actuels.
              </p>
            ) : (
              s.results.experts.map((expert, index) => (
                <ExpertCard
                  key={expert.user_id}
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
              ))
            )}
          </section>
        </div>
      ) : null}
    </div>
  );
}
