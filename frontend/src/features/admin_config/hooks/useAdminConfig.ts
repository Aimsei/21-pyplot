import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../../../shared/services/apiClient";
import { referenceService } from "../../../shared/services/referenceService";
import type { ActiveConfig, Department, Diagnostics } from "../../../shared/types/api";
import { adminService } from "../services/adminService";

export function useAdminConfig() {
  const [activeConfig, setActiveConfig] = useState<ActiveConfig | null>(null);
  const [diagnostics, setDiagnostics] = useState<Diagnostics | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cfg, diag, depts] = await Promise.all([
        adminService.getConfig(),
        adminService.getDiagnostics(),
        referenceService.listDepartments().catch(() => [] as Department[]),
      ]);
      setActiveConfig(cfg);
      setDiagnostics(diag);
      setDepartments(depts);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const triggerPurge = useCallback(async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const rep = await adminService.runPurgeGdpr();
      setNotice(
        `Purge RGPD/CSE terminée (TTL ${rep.ttl_days} j) : ${rep.anonymized_solicitations_count} sollicitation(s) anonymisée(s).`,
      );
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }, [load]);

  const triggerMaintenance = useCallback(async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const rep = await adminService.runMaintenance();
      setNotice(
        `Maintenance exécutée : ${rep.expired_focus_users_reset} Focus levé(s), ${rep.expired_questions_marked} question(s) expirée(s), ${rep.flow_aggregates_upserted} agrégat(s) de flux inter-départements mis à jour.`,
      );
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }, [load]);

  return {
    activeConfig,
    diagnostics,
    departments,
    loading,
    busy,
    error,
    notice,
    reload: load,
    triggerPurge,
    triggerMaintenance,
  };
}
