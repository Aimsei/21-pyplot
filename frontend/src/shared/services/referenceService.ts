/** Appels aux référentiels partagés (départements, postes, compétences, groupes, annuaire). */

import type {
  Department,
  JobDescription,
  SecurityGroup,
  Skill,
  UserDirectoryItem,
} from "../types/api";
import { apiRequest } from "./apiClient";

export const referenceService = {
  listDepartments: () => apiRequest<Department[]>("/departments"),
  listJobDescriptions: (departmentId?: string) =>
    apiRequest<JobDescription[]>("/job-descriptions", {
      query: departmentId ? { department_id: departmentId } : undefined,
    }),
  listSkills: (q?: string) => apiRequest<Skill[]>("/skills", { query: q ? { q } : undefined }),
  listSecurityGroups: () => apiRequest<SecurityGroup[]>("/security-groups"),
  listDirectory: () => apiRequest<UserDirectoryItem[]>("/users/directory"),
};
