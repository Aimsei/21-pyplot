/** Appels API de l'Espace Manager (fiches de poste, onboarding, validation d'idées, passation). */

import { apiRequest } from "../../../shared/services/apiClient";
import type {
  HandoverKit,
  Initiative,
  InitiativeDetail,
  JobDescription,
  UserDirectoryItem,
  UserRole,
} from "../../../shared/types/api";

export const managerService = {
  listJobDescriptions: () => apiRequest<JobDescription[]>("/manager/job-descriptions"),

  createJobDescription: (payload: {
    department_id: string;
    title: string;
    summary: string;
    responsibilities: string;
  }) => apiRequest<JobDescription>("/manager/job-descriptions", { method: "POST", body: payload }),

  updateJobDescription: (
    id: string,
    payload: {
      department_id?: string;
      title?: string;
      summary?: string;
      responsibilities?: string;
    },
  ) =>
    apiRequest<JobDescription>(`/manager/job-descriptions/${id}`, {
      method: "PATCH",
      body: payload,
    }),

  onboardUser: (payload: {
    email: string;
    full_name: string;
    role: UserRole;
    hierarchy_level: number;
    department_id: string;
    manager_id: string | null;
    job_description_id: string | null;
    group_ids: string[];
    departure_date: string | null;
  }) => apiRequest<UserDirectoryItem>("/manager/users", { method: "POST", body: payload }),

  updateAssignment: (
    userId: string,
    payload: {
      department_id?: string;
      job_description_id?: string | null;
      departure_date?: string | null;
      clear_departure_date?: boolean;
    },
  ) =>
    apiRequest<UserDirectoryItem>(`/manager/users/${userId}/assignment`, {
      method: "PATCH",
      body: payload,
    }),

  listPendingIdeas: () => apiRequest<Initiative[]>("/manager/pending-ideas"),

  decideIdea: (
    id: string,
    decision: "approve_idea" | "approve_scoping" | "reject_archive",
    comment: string | null,
  ) =>
    apiRequest<InitiativeDetail>(`/manager/initiatives/${id}/decision`, {
      method: "POST",
      body: { decision, comment },
    }),

  getHandoverKit: (userId: string) => apiRequest<HandoverKit>(`/manager/handover/${userId}`),
};
