import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../services/apiClient";
import type { AvailabilityStatus, Initiative, Question, UserProfile } from "../types/api";

export interface SidebarBadgeCounts {
  openExchanges: number;
  pendingSkills: number;
  pendingIdeas: number;
  availability: AvailabilityStatus;
}

const EMPTY_COUNTS: SidebarBadgeCounts = {
  openExchanges: 0,
  pendingSkills: 0,
  pendingIdeas: 0,
  availability: "open",
};

/**
 * Charge de manière légère et non bloquante les pastilles utiles de la sidebar :
 * - Questions ouvertes à clôturer / assignées
 * - Compétences inférées en attente de validation 1-clic
 * - Idées en attente de validation manager (uniquement si manager/admin)
 */
export function useSidebarBadges(
  userId: string | undefined,
  isManagerOrAdmin: boolean,
  refreshKey: string,
): SidebarBadgeCounts {
  const [counts, setCounts] = useState<SidebarBadgeCounts>(EMPTY_COUNTS);

  const load = useCallback(async () => {
    if (!userId) {
      setCounts(EMPTY_COUNTS);
      return;
    }
    const [mine, profile, pendingIdeas] = await Promise.allSettled([
      apiRequest<Question[]>("/questions", { query: { mine: true } }),
      apiRequest<UserProfile>("/profile/me"),
      isManagerOrAdmin
        ? apiRequest<Initiative[]>("/manager/initiatives/pending")
        : Promise.resolve([] as Initiative[]),
    ]);

    const openExchanges =
      mine.status === "fulfilled"
        ? mine.value.filter((q) => q.status === "open").length
        : 0;
    const pendingSkills =
      profile.status === "fulfilled"
        ? profile.value.skills.filter((s) => !s.is_validated_by_user && !s.is_hidden_by_user).length
        : 0;
    const availability: AvailabilityStatus =
      profile.status === "fulfilled" ? profile.value.shield.effective_availability : "open";
    const pendingIdeasCount =
      pendingIdeas.status === "fulfilled" ? pendingIdeas.value.length : 0;

    setCounts({
      openExchanges,
      pendingSkills,
      pendingIdeas: pendingIdeasCount,
      availability,
    });
  }, [userId, isManagerOrAdmin]);

  useEffect(() => {
    void load();
  }, [load, refreshKey]);

  return counts;
}
