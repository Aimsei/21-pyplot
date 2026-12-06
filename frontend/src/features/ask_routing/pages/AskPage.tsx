import { useEffect, useMemo, useRef } from "react";
import { Alert } from "../../../shared/components/Alert";
import { ContactModal } from "../../../shared/components/ContactModal";
import { SkeletonList } from "../../../shared/components/Skeleton";
import { useToast } from "../../../shared/components/ToastProvider";
import type { ExpertRecommendation } from "../../../shared/types/api";
import { ExpertCard } from "../components/ExpertCard";
import { SearchBar } from "../components/SearchBar";
import { SimilarQuestionsList } from "../components/SimilarQuestionsList";
import { useAskSearch } from "../hooks/useAskSearch";

interface AskPageProps {
  onOpenFeedback: () => void;
}

export function AskPage({ onOpenFeedback }: AskPageProps) {
  const s = useAskSearch();
  const { push } = useToast();
  const lastNoticeRef = useRef<string | null>(null);

  useEffect(() => {
    if (s.notice && s.notice !== lastNoticeRef.current) {
      lastNoticeRef.current = s.notice;
      push(s.notice, "ok");
    } else if (!s.notice) {
      lastNoticeRef.current = null;
    }
  }, [s.notice, push]);

  const experts = useMemo(() => s.results?.experts ?? [], [s.results]);

  const activeContactExpert = useMemo(
    () =>
      s.activeContactTargetId
        ? (experts.find((e) => e.user_id === s.activeContactTargetId) ?? null)
        : null,
    [s.activeContactTargetId, experts],
  );

  const firstAvailableAlternative = useMemo(
    () =>
      experts.find(
        (e) => !e.shield.is_heavily_solicited && e.shield.effective_availability === "open",
      ) ?? null,
    [experts],
  );

  const hasResults = s.results !== null;

  return (
    <div className="stack-lg">
      <SearchBar
        appTitle={s.config.app_title}
        compact={hasResults || s.loading}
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
        onSubmit={(override) => void s.runSearch(override)}
      />

      {s.error ? <Alert tone="error">{s.error}</Alert> : null}
      {s.notice ? (
        <Alert tone="ok">
          <div className="row-between">
            <span>{s.notice}</span>
            <button type="button" className="btn-sm" onClick={onOpenFeedback}>
              Voir Mes échanges →
            </button>
          </div>
        </Alert>
      ) : null}

      {s.loading ? (
        <SkeletonList count={3} label="Recherche des collègues les plus pertinents…" />
      ) : s.results ? (
        <div className="stack-lg" aria-live="polite">
          {s.results.similar_questions.length > 0 ? (
            <SimilarQuestionsList
              questions={s.results.similar_questions}
              onVote={(qid, val) => void s.voteSimilarQuestion(qid, val)}
              onContactReferent={(qid, rid, ch) => void s.contactPastReferent(qid, rid, ch)}
            />
          ) : null}

          <section aria-labelledby="experts-heading" className="stack">
            <h2 id="experts-heading">Collègues recommandés ({experts.length})</h2>

            {experts.length === 0 ? (
              <p className="card-muted muted">
                Aucun collègue ne correspond aux filtres sélectionnés.
              </p>
            ) : (
              experts.map((expert: ExpertRecommendation) => {
                const altName =
                  expert.shield.is_heavily_solicited &&
                  firstAvailableAlternative &&
                  firstAvailableAlternative.user_id !== expert.user_id
                    ? firstAvailableAlternative.full_name
                    : null;
                return (
                  <ExpertCard
                    key={expert.user_id}
                    expert={expert}
                    alternativeExpertName={altName}
                    isContactOpen={s.activeContactTargetId === expert.user_id}
                    isContacting={s.contactingTargetId === expert.user_id}
                    isSolicitationSaved={Boolean(s.createdQuestionByTarget[expert.user_id])}
                    onRequestContact={(uid, ch) => void s.contactExpert(uid, ch)}
                    onToggleContact={() =>
                      s.setActiveContactTargetId(
                        s.activeContactTargetId === expert.user_id ? null : expert.user_id,
                      )
                    }
                  />
                );
              })
            )}
          </section>
        </div>
      ) : null}

      <ContactModal
        open={activeContactExpert !== null}
        contact={activeContactExpert?.contact ?? null}
        targetName={activeContactExpert?.full_name ?? "le collègue"}
        onClose={() => s.setActiveContactTargetId(null)}
      />
    </div>
  );
}
