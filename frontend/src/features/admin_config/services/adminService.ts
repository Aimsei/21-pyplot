/** Appels API du module Admin & Conformité RGPD/CSE. */

import { apiRequest } from "../../../shared/services/apiClient";
import type {
  ActiveConfig,
  Diagnostics,
  MaintenanceReport,
  PurgeReport,
} from "../../../shared/types/api";

export const adminService = {
  getConfig: () => apiRequest<ActiveConfig>("/admin/config"),
  getDiagnostics: () => apiRequest<Diagnostics>("/admin/diagnostics"),
  runPurgeGdpr: () => apiRequest<PurgeReport>("/admin/jobs/purge-gdpr", { method: "POST" }),
  runMaintenance: () =>
    apiRequest<MaintenanceReport>("/admin/jobs/maintenance", { method: "POST" }),
};
