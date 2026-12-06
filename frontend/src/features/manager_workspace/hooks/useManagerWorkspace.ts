import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../../../shared/services/apiClient";
import { referenceService } from "../../../shared/services/referenceService";
import type {
  Department,
  HandoverKit,
  Initiative,
  JobDescription,
  SecurityGroup,
  UserDirectoryItem,
  UserRole,
} from "../../../shared/types/api";
import { managerService } from "../services/managerService";

export type ManagerTab = "ideas" | "jobs" | "team" | "handover";

function readInitialManagerTab(fallback: ManagerTab): ManagerTab {
  const param = new URLSearchParams(window.location.search).get("tab");
  if (param === "ideas" || param === "jobs" || param === "team" || param === "handover") {
    return param;
  }
  return fallback;
}

export function useManagerWorkspace(defaultTab: ManagerTab) {
  const [tab, setTabState] = useState<ManagerTab>(() => readInitialManagerTab(defaultTab));

  const setTab = useCallback((next: ManagerTab) => {
    setTabState(next);
    const params = new URLSearchParams(window.location.search);
    params.set("tab", next);
    const target = `${window.location.pathname}?${params.toString()}`;
    window.history.replaceState(null, "", target);
  }, []);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [groups, setGroups] = useState<SecurityGroup[]>([]);
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [users, setUsers] = useState<UserDirectoryItem[]>([]);
  const [pendingIdeas, setPendingIdeas] = useState<Initiative[]>([]);
  const [handoverKit, setHandoverKit] = useState<HandoverKit | null>(null);
  const [selectedHandoverUserId, setSelectedHandoverUserId] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [d, g, j, u, pending] = await Promise.all([
        referenceService.listDepartments(),
        referenceService.listSecurityGroups(),
        managerService.listJobDescriptions(),
        referenceService.listDirectory(),
        managerService.listPendingIdeas(),
      ]);
      setDepartments(d);
      setGroups(g);
      setJobs(j);
      setUsers(u);
      setPendingIdeas(pending);
      const departing = u.find((usr) => usr.departure_date !== null);
      if (departing && !selectedHandoverUserId) {
        setSelectedHandoverUserId(departing.id);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [selectedHandoverUserId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const decideIdea = useCallback(
    async (
      id: string,
      decision: "approve_idea" | "approve_scoping" | "reject_archive",
      comment: string,
    ) => {
      setError(null);
      setNotice(null);
      try {
        const updated = await managerService.decideIdea(id, decision, comment.trim() || null);
        setNotice(`Décision enregistrée pour « ${updated.title} » → ${updated.status_label}.`);
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const createJob = useCallback(
    async (departmentId: string, title: string, summary: string, responsibilities: string) => {
      setError(null);
      setNotice(null);
      try {
        const created = await managerService.createJobDescription({
          department_id: departmentId,
          title: title.trim(),
          summary: summary.trim(),
          responsibilities: responsibilities.trim(),
        });
        setNotice(`Fiche de poste « ${created.title} » créée et vectorisée.`);
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const updateJob = useCallback(
    async (id: string, title: string, summary: string, responsibilities: string) => {
      setError(null);
      setNotice(null);
      try {
        const updated = await managerService.updateJobDescription(id, {
          title: title.trim(),
          summary: summary.trim(),
          responsibilities: responsibilities.trim(),
        });
        setNotice(`Fiche de poste « ${updated.title} » mise à jour et re-vectorisée.`);
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const onboardUser = useCallback(
    async (payload: {
      email: string;
      full_name: string;
      role: UserRole;
      hierarchy_level: number;
      department_id: string;
      job_description_id: string | null;
      group_ids: string[];
      departure_date: string | null;
    }) => {
      setError(null);
      setNotice(null);
      try {
        const created = await managerService.onboardUser({ ...payload, manager_id: null });
        setNotice(`Collaborateur « ${created.full_name} » onboardé.`);
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const setDepartureDate = useCallback(
    async (userId: string, departureDate: string) => {
      setError(null);
      setNotice(null);
      try {
        await managerService.updateAssignment(userId, {
          departure_date: departureDate || null,
          clear_departure_date: !departureDate,
        });
        setNotice("Date de départ mise à jour.");
        await loadAll();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadAll],
  );

  const generateHandover = useCallback(async (userId: string) => {
    if (!userId) return;
    setError(null);
    try {
      const kit = await managerService.getHandoverKit(userId);
      setHandoverKit(kit);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  return {
    tab,
    setTab,
    departments,
    groups,
    jobs,
    users,
    pendingIdeas,
    handoverKit,
    selectedHandoverUserId,
    setSelectedHandoverUserId,
    loading,
    error,
    notice,
    decideIdea,
    createJob,
    updateJob,
    onboardUser,
    setDepartureDate,
    generateHandover,
  };
}
