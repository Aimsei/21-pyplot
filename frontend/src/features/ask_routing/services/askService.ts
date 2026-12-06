/** Appels API du parcours « Poser une question / Trouver un expert ». */

import { apiRequest } from "../../../shared/services/apiClient";
import type {
  AskSearchResponse,
  MessagingChannel,
  QuestionDetail,
  QuestionVisibility,
  Solicitation,
  UrgencyLevel,
} from "../../../shared/types/api";

export interface AskSearchParams {
  query: string;
  department_id?: string | null;
  job_description_id?: string | null;
  urgency_level: UrgencyLevel;
  include_expired_questions: boolean;
}

export interface CreateQuestionContactParams {
  question_text: string;
  target_user_id: string;
  urgency_level: UrgencyLevel;
  urgency_reason?: string | null;
  channel: MessagingChannel;
  is_temporary: boolean;
  visibility: QuestionVisibility;
  allowed_group_ids: string[];
  is_private_ephemeral: boolean;
}

export const askService = {
  search: (params: AskSearchParams) =>
    apiRequest<AskSearchResponse>("/search/ask", { method: "POST", body: params }),

  voteQuestion: (questionId: string, isUseful: boolean) =>
    apiRequest<QuestionDetail>(`/questions/${questionId}/vote`, {
      method: "POST",
      body: { is_useful: isUseful },
    }),

  createQuestionAndContact: (params: CreateQuestionContactParams) =>
    apiRequest<QuestionDetail>("/questions", { method: "POST", body: params }),

  createDirectSolicitation: (params: {
    question_id: string;
    target_user_id: string;
    question_text: string;
    urgency_level: UrgencyLevel;
    channel: MessagingChannel;
  }) => apiRequest<Solicitation>("/solicitations", { method: "POST", body: params }),
};
