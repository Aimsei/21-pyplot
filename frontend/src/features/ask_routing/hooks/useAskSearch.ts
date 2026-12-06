import { useCallback, useEffect, useRef, useState } from "react";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { getErrorMessage } from "../../../shared/services/apiClient";
import { referenceService } from "../../../shared/services/referenceService";
import type {
  AskSearchResponse,
  Department,
  JobDescription,
  MessagingChannel,
  QuestionVisibility,
  SecurityGroup,
  UrgencyLevel,
} from "../../../shared/types/api";
import { askService } from "../services/askService";

export function useAskSearch() {
  const config = useRuntimeConfig();
  const [query, setQuery] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [jobDescriptionId, setJobDescriptionId] = useState("");
  const [urgencyLevel, setUrgencyLevel] = useState<UrgencyLevel>("normal");
  const [urgencyReason, setUrgencyReason] = useState("");
  const [isTemporary, setIsTemporary] = useState(false);
  const [includeExpired, setIncludeExpired] = useState(true);
  const [visibility, setVisibility] = useState<QuestionVisibility>("public");
  const [allowedGroupIds, setAllowedGroupIds] = useState<string[]>([]);
  const [isPrivateEphemeral, setIsPrivateEphemeral] = useState(false);

  const [departments, setDepartments] = useState<Department[]>([]);
  const [jobDescriptions, setJobDescriptions] = useState<JobDescription[]>([]);
  const [securityGroups, setSecurityGroups] = useState<SecurityGroup[]>([]);

  const [results, setResults] = useState<AskSearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [activeContactTargetId, setActiveContactTargetId] = useState<string | null>(null);
  const [contactingTargetId, setContactingTargetId] = useState<string | null>(null);
  const contactingRef = useRef<Set<string>>(new Set());
  const [createdQuestionByTarget, setCreatedQuestionByTarget] = useState<Record<string, string>>(
    {},
  );
  const [lastSearchMs, setLastSearchMs] = useState<number | null>(null);

  useEffect(() => {
    void Promise.all([
      referenceService.listDepartments(),
      referenceService.listJobDescriptions(),
      referenceService.listSecurityGroups(),
    ])
      .then(([depts, jds, groups]) => {
        setDepartments(depts);
        setJobDescriptions(jds);
        setSecurityGroups(groups);
      })
      .catch(() => {
        // Filtres optionnels
      });
  }, []);

  const runSearch = useCallback(
    async (overrideQuery?: string) => {
      const q = (overrideQuery ?? query).trim();
      if (q.length < 2) {
        setError("Saisissez au moins 2 caractères pour lancer la recherche.");
        return;
      }
      setLoading(true);
      setError(null);
      setNotice(null);
      setActiveContactTargetId(null);
      setCreatedQuestionByTarget({});
      const start = performance.now();
      try {
        const data = await askService.search({
          query: q,
          department_id: departmentId || null,
          job_description_id: jobDescriptionId || null,
          urgency_level: urgencyLevel,
          include_expired_questions: includeExpired,
        });
        setResults(data);
        setLastSearchMs(Math.round(performance.now() - start));
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    },
    [query, departmentId, jobDescriptionId, urgencyLevel, includeExpired],
  );

  const voteSimilarQuestion = useCallback(async (questionId: string, isUseful: boolean) => {
    setError(null);
    try {
      const updated = await askService.voteQuestion(questionId, isUseful);
      setResults((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          similar_questions: prev.similar_questions.map((sq) =>
            sq.id === questionId
              ? {
                  ...sq,
                  usefulness_score: updated.usefulness_score,
                  my_vote: updated.my_vote,
                }
              : sq,
          ),
        };
      });
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  const contactExpert = useCallback(
    async (targetUserId: string, channel?: MessagingChannel) => {
      if (!results) return;
      if (createdQuestionByTarget[targetUserId]) {
        setActiveContactTargetId(targetUserId);
        return;
      }
      if (contactingRef.current.has(targetUserId)) {
        return;
      }
      if (visibility === "restricted" && allowedGroupIds.length === 0) {
        setError("Sélectionnez au moins un groupe autorisé pour une question restreinte.");
        return;
      }
      contactingRef.current.add(targetUserId);
      setContactingTargetId(targetUserId);
      setError(null);
      setNotice(null);
      try {
        const chosenChannel = channel ?? config.default_messaging_channel;
        const created = await askService.createQuestionAndContact({
          question_text: results.query,
          target_user_id: targetUserId,
          urgency_level: urgencyLevel,
          urgency_reason: urgencyLevel === "critical" ? urgencyReason.trim() || null : null,
          channel: chosenChannel,
          is_temporary: isTemporary,
          visibility,
          allowed_group_ids: visibility === "restricted" ? allowedGroupIds : [],
          is_private_ephemeral: isPrivateEphemeral,
        });
        setCreatedQuestionByTarget((prev) => ({ ...prev, [targetUserId]: created.id }));
        setActiveContactTargetId(targetUserId);
        setNotice(
          `Message préparé pour ${created.final_referent_name ?? "votre collègue"}. Retrouvez cet échange dans « Mes échanges ».`,
        );
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        contactingRef.current.delete(targetUserId);
        setContactingTargetId((prev) => (prev === targetUserId ? null : prev));
      }
    },
    [
      results,
      createdQuestionByTarget,
      config.default_messaging_channel,
      urgencyLevel,
      urgencyReason,
      isTemporary,
      visibility,
      allowedGroupIds,
      isPrivateEphemeral,
    ],
  );

  const contactPastReferent = useCallback(
    async (questionId: string, referentId: string, channel: MessagingChannel) => {
      if (!results) return;
      setError(null);
      try {
        await askService.createDirectSolicitation({
          question_id: questionId,
          target_user_id: referentId,
          question_text: results.query,
          urgency_level: "normal",
          channel,
        });
        setNotice("Sollicitation directe vers le référent de la question passée enregistrée.");
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [results],
  );

  const filteredJobs = departmentId
    ? jobDescriptions.filter((jd) => jd.department_id === departmentId)
    : jobDescriptions;

  return {
    config,
    query,
    setQuery,
    departmentId,
    setDepartmentId: (val: string) => {
      setDepartmentId(val);
      setJobDescriptionId("");
    },
    jobDescriptionId,
    setJobDescriptionId,
    urgencyLevel,
    setUrgencyLevel,
    urgencyReason,
    setUrgencyReason,
    isTemporary,
    setIsTemporary,
    includeExpired,
    setIncludeExpired,
    visibility,
    setVisibility: (val: QuestionVisibility) => {
      setVisibility(val);
      if (val === "public") {
        setAllowedGroupIds([]);
      }
    },
    allowedGroupIds,
    toggleAllowedGroupId: (gid: string) => {
      setAllowedGroupIds((prev) =>
        prev.includes(gid) ? prev.filter((id) => id !== gid) : [...prev, gid],
      );
    },
    isPrivateEphemeral,
    setIsPrivateEphemeral,
    departments,
    jobDescriptions: filteredJobs,
    securityGroups,
    results,
    loading,
    error,
    notice,
    lastSearchMs,
    activeContactTargetId,
    setActiveContactTargetId,
    contactingTargetId,
    createdQuestionByTarget,
    runSearch,
    voteSimilarQuestion,
    contactExpert,
    contactPastReferent,
  };
}
