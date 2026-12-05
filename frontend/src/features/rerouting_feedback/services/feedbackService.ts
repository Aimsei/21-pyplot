/** Appels API du parcours Feedback, clôture libre et Rerouting. */

import { apiRequest } from "../../../shared/services/apiClient";
import type { Question, QuestionDetail, Solicitation } from "../../../shared/types/api";

export const feedbackService = {
  listMySolicitations: () => apiRequest<Solicitation[]>("/solicitations/mine"),

  listQuestions: (params: { mine?: boolean; targeted_to_me?: boolean }) =>
    apiRequest<Question[]>("/questions", { query: params }),

  getQuestionDetail: (id: string) => apiRequest<QuestionDetail>(`/questions/${id}`),

  voteQuestion: (id: string, isUseful: boolean) =>
    apiRequest<QuestionDetail>(`/questions/${id}/vote`, {
      method: "POST",
      body: { is_useful: isUseful },
    }),

  resolveQuestion: (
    id: string,
    payload: {
      status: "resolved" | "unresolved" | "unknown";
      resolution_notes: string | null;
      resolution_links: string[];
      resolution_attachment_ref: string | null;
    },
  ) =>
    apiRequest<QuestionDetail>(`/questions/${id}/resolve`, {
      method: "POST",
      body: payload,
    }),

  rerouteQuestion: (id: string, payload: { to_user_id: string; reason: string | null }) =>
    apiRequest<QuestionDetail>(`/questions/${id}/reroute`, {
      method: "POST",
      body: payload,
    }),

  feedbackSolicitation: (id: string, wasUseful: boolean) =>
    apiRequest<Solicitation>(`/solicitations/${id}/feedback`, {
      method: "POST",
      body: { was_useful: wasUseful },
    }),
};
