/** Appels API du module Projets & Idées (catalogue, radar doublons temps réel, fusions, esprit critique). */

import { apiRequest } from "../../../shared/services/apiClient";
import type {
  CriticalFriend,
  Initiative,
  InitiativeDetail,
  InitiativeStatus,
  SimilarityCheckResponse,
  VisibilityLevel,
} from "../../../shared/types/api";

export const initiativesService = {
  list: (filters: {
    status?: string;
    department_id?: string;
    visibility?: string;
    q?: string;
  }) => apiRequest<Initiative[]>("/initiatives", { query: filters }),

  getDetail: (id: string) => apiRequest<InitiativeDetail>(`/initiatives/${id}`),

  checkSimilarity: (
    payload: {
      title: string;
      public_summary: string;
      full_description?: string | null;
      exclude_initiative_id?: string | null;
    },
    signal?: AbortSignal,
  ) =>
    apiRequest<SimilarityCheckResponse>("/initiatives/check-similarity", {
      method: "POST",
      body: payload,
      signal,
    }),

  create: (payload: {
    title: string;
    public_summary: string;
    full_description: string | null;
    visibility: VisibilityLevel;
    allowed_group_ids: string[];
    status: "idea" | "scoping" | "in_progress" | "deployed";
    department_id: string | null;
    skill_ids: string[];
    member_user_ids: string[];
  }) => apiRequest<InitiativeDetail>("/initiatives", { method: "POST", body: payload }),

  update: (
    id: string,
    payload: {
      status?: InitiativeStatus;
      archive_reason?: string | null;
      title?: string;
      public_summary?: string;
    },
  ) => apiRequest<InitiativeDetail>(`/initiatives/${id}`, { method: "PATCH", body: payload }),

  merge: (sourceId: string, targetId: string, notes: string | null) =>
    apiRequest<InitiativeDetail>(`/initiatives/${sourceId}/merge`, {
      method: "POST",
      body: { target_initiative_id: targetId, notes },
    }),

  getCriticalFriends: (id: string) =>
    apiRequest<CriticalFriend[]>(`/initiatives/${id}/critical-friends`),
};
