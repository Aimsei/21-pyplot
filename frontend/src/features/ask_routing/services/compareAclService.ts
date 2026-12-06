/** Appels API pour la double vue ACL (comparaison split-screen, mode dev_local uniquement). */

import { apiRequest } from "../../../shared/services/apiClient";
import type { AskSearchResponse, Initiative } from "../../../shared/types/api";

export const compareAclService = {
  searchAsUser: (userId: string, query: string) =>
    apiRequest<AskSearchResponse>("/search/ask", {
      method: "POST",
      body: {
        query,
        urgency_level: "normal",
        include_expired_questions: true,
      },
      devUserIdOverride: userId,
    }),

  listInitiativesAsUser: (userId: string, q?: string) =>
    apiRequest<Initiative[]>("/initiatives", {
      query: q ? { q } : {},
      devUserIdOverride: userId,
    }),
};
