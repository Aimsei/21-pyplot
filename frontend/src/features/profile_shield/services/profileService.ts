/** Appels API du module Mon Profil & Bouclier. */

import { apiRequest } from "../../../shared/services/apiClient";
import type { AvailabilityStatus, UserProfile, UserSkill } from "../../../shared/types/api";

export const profileService = {
  getMe: () => apiRequest<UserProfile>("/profile/me"),

  updateAvailability: (payload: {
    availability_status: AvailabilityStatus;
    focus_until: string | null;
    weekly_quota_max: number;
    is_volunteer_reviewer: boolean;
  }) => apiRequest<UserProfile>("/profile/availability", { method: "PATCH", body: payload }),

  addSkill: (skillId: string, proficiencyLevel: number) =>
    apiRequest<UserSkill>("/profile/skills", {
      method: "POST",
      body: { skill_id: skillId, proficiency_level: proficiencyLevel },
    }),

  updateSkill: (
    skillId: string,
    payload: {
      is_validated_by_user?: boolean;
      is_hidden_by_user?: boolean;
      proficiency_level?: number;
    },
  ) => apiRequest<UserSkill>(`/profile/skills/${skillId}`, { method: "PATCH", body: payload }),
};
