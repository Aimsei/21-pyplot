import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../../../shared/services/apiClient";
import { referenceService } from "../../../shared/services/referenceService";
import type {
  Question,
  QuestionDetail,
  Solicitation,
  UserDirectoryItem,
} from "../../../shared/types/api";
import { feedbackService } from "../services/feedbackService";

export type FeedbackTab = "mine" | "targeted" | "solicitations";

function readInitialTab(): FeedbackTab {
  const param = new URLSearchParams(window.location.search).get("tab");
  if (param === "targeted" || param === "solicitations" || param === "mine") return param;
  return "mine";
}

export function useFeedback() {
  const [tab, setTabState] = useState<FeedbackTab>(readInitialTab);
  const [myQuestions, setMyQuestions] = useState<Question[]>([]);
  const [targetedQuestions, setTargetedQuestions] = useState<Question[]>([]);
  const [solicitations, setSolicitations] = useState<Solicitation[]>([]);
  const [directory, setDirectory] = useState<UserDirectoryItem[]>([]);
  const [detailsById, setDetailsById] = useState<Record<string, QuestionDetail>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const setTab = useCallback((next: FeedbackTab) => {
    setTabState(next);
    const params = new URLSearchParams(window.location.search);
    if (next === "mine") params.delete("tab");
    else params.set("tab", next);
    const qs = params.toString();
    const target = `${window.location.pathname}${qs ? `?${qs}` : ""}`;
    window.history.replaceState(null, "", target);
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [mine, targeted, sols, dir] = await Promise.all([
        feedbackService.listQuestions({ mine: true }),
        feedbackService.listQuestions({ targeted_to_me: true }),
        feedbackService.listMySolicitations(),
        referenceService.listDirectory(),
      ]);
      setMyQuestions(mine);
      setTargetedQuestions(targeted);
      setSolicitations(sols);
      setDirectory(dir);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const loadDetail = useCallback(async (questionId: string) => {
    try {
      const detail = await feedbackService.getQuestionDetail(questionId);
      setDetailsById((prev) => ({ ...prev, [questionId]: detail }));
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  const resolve = useCallback(
    async (
      questionId: string,
      status: "resolved" | "unresolved" | "unknown",
      notes: string,
      linksRaw: string,
      attachmentRef: string,
    ) => {
      setError(null);
      setNotice(null);
      try {
        const links = linksRaw
          .split(/\r?\n/)
          .map((s) => s.trim())
          .filter(Boolean);
        const updated = await feedbackService.resolveQuestion(questionId, {
          status,
          resolution_notes: notes.trim() || null,
          resolution_links: links,
          resolution_attachment_ref: attachmentRef.trim() || null,
        });
        setDetailsById((prev) => ({ ...prev, [questionId]: updated }));
        setNotice("Statut et compte-rendu enregistrés.");
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const reroute = useCallback(
    async (questionId: string, toUserId: string, reason: string) => {
      setError(null);
      setNotice(null);
      if (!toUserId) {
        setError("Sélectionnez le nouveau référent.");
        return;
      }
      try {
        const updated = await feedbackService.rerouteQuestion(questionId, {
          to_user_id: toUserId,
          reason: reason.trim() || null,
        });
        setDetailsById((prev) => ({ ...prev, [questionId]: updated }));
        setNotice(
          `Redirection enregistrée vers ${updated.final_referent_name ?? "le nouveau référent"}. Le scoring des prochaines requêtes en tiendra compte automatiquement.`,
        );
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const vote = useCallback(
    async (questionId: string, isUseful: boolean) => {
      setError(null);
      try {
        const updated = await feedbackService.voteQuestion(questionId, isUseful);
        setDetailsById((prev) => ({ ...prev, [questionId]: updated }));
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const rateSolicitation = useCallback(
    async (solicitationId: string, wasUseful: boolean) => {
      setError(null);
      try {
        await feedbackService.feedbackSolicitation(solicitationId, wasUseful);
        setNotice("Retour d'utilité enregistré.");
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  return {
    tab,
    setTab,
    myQuestions,
    targetedQuestions,
    solicitations,
    directory,
    detailsById,
    loading,
    error,
    notice,
    loadDetail,
    resolve,
    reroute,
    vote,
    rateSolicitation,
  };
}
