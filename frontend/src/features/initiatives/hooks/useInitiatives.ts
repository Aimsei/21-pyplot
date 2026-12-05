import { useCallback, useEffect, useState } from "react";
import { useDebounce } from "../../../shared/hooks/useDebounce";
import { getErrorMessage } from "../../../shared/services/apiClient";
import { referenceService } from "../../../shared/services/referenceService";
import type {
  CriticalFriend,
  Department,
  Initiative,
  InitiativeDetail,
  InitiativeStatus,
  SecurityGroup,
  SimilarityCheckResponse,
  Skill,
  UserDirectoryItem,
  VisibilityLevel,
} from "../../../shared/types/api";
import { initiativesService } from "../services/initiativesService";

export function useInitiatives() {
  const [items, setItems] = useState<Initiative[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [groups, setGroups] = useState<SecurityGroup[]>([]);
  const [directory, setDirectory] = useState<UserDirectoryItem[]>([]);

  // Filtres catalogue
  const [statusFilter, setStatusFilter] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("");
  const [visibilityFilter, setVisibilityFilter] = useState("");
  const [searchFilter, setSearchFilter] = useState("");
  const debouncedSearch = useDebounce(searchFilter, 250);

  // Formulaire de création + détection doublons temps réel
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [publicSummary, setPublicSummary] = useState("");
  const [fullDescription, setFullDescription] = useState("");
  const [visibility, setVisibility] = useState<VisibilityLevel>("public");
  const [selectedGroupIds, setSelectedGroupIds] = useState<string[]>([]);
  const [initialStatus, setInitialStatus] = useState<
    "idea" | "scoping" | "in_progress" | "deployed"
  >("idea");
  const [departmentId, setDepartmentId] = useState("");
  const [selectedSkillIds, setSelectedSkillIds] = useState<string[]>([]);
  const [selectedMemberIds, setSelectedMemberIds] = useState<string[]>([]);

  const debouncedDraftTitle = useDebounce(title, 350);
  const debouncedDraftSummary = useDebounce(publicSummary, 350);
  const [similarity, setSimilarity] = useState<SimilarityCheckResponse | null>(null);
  const [simLoading, setSimLoading] = useState(false);

  // Détail sélectionné & Esprit critique
  const [selectedDetail, setSelectedDetail] = useState<InitiativeDetail | null>(null);
  const [criticalFriends, setCriticalFriends] = useState<CriticalFriend[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([
      referenceService.listDepartments(),
      referenceService.listSkills(),
      referenceService.listSecurityGroups(),
      referenceService.listDirectory(),
    ])
      .then(([d, s, g, dir]) => {
        setDepartments(d);
        setSkills(s);
        setGroups(g);
        setDirectory(dir);
      })
      .catch(() => {
        // Ignoré, sera signalé par l'appel principal si besoin
      });
  }, []);

  const loadList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await initiativesService.list({
        status: statusFilter || undefined,
        department_id: departmentFilter || undefined,
        visibility: visibilityFilter || undefined,
        q: debouncedSearch.trim() || undefined,
      });
      setItems(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [statusFilter, departmentFilter, visibilityFilter, debouncedSearch]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  // Radar doublons (> 0.85) et synergies (0.70–0.85) en temps réel pendant la saisie
  useEffect(() => {
    if (!showCreate) return;
    const combined = `${debouncedDraftTitle} ${debouncedDraftSummary}`.trim();
    if (combined.length < 6) {
      setSimilarity(null);
      return;
    }
    const ctrl = new AbortController();
    setSimLoading(true);
    void initiativesService
      .checkSimilarity(
        {
          title: debouncedDraftTitle,
          public_summary: debouncedDraftSummary,
        },
        ctrl.signal,
      )
      .then((res) => setSimilarity(res))
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
      })
      .finally(() => setSimLoading(false));
    return () => ctrl.abort();
  }, [showCreate, debouncedDraftTitle, debouncedDraftSummary]);

  const openDetail = useCallback(async (id: string) => {
    setError(null);
    setCriticalFriends([]);
    try {
      const detail = await initiativesService.getDetail(id);
      setSelectedDetail(detail);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  const loadCriticalFriends = useCallback(async (id: string) => {
    setError(null);
    try {
      const list = await initiativesService.getCriticalFriends(id);
      setCriticalFriends(list);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  const createInitiative = useCallback(async () => {
    setError(null);
    setNotice(null);
    try {
      const created = await initiativesService.create({
        title: title.trim(),
        public_summary: publicSummary.trim(),
        full_description: fullDescription.trim() || null,
        visibility,
        allowed_group_ids: visibility === "public" ? [] : selectedGroupIds,
        status: initialStatus,
        department_id: departmentId || null,
        skill_ids: selectedSkillIds,
        member_user_ids: selectedMemberIds,
      });
      setTitle("");
      setPublicSummary("");
      setFullDescription("");
      setVisibility("public");
      setSelectedGroupIds([]);
      setSelectedSkillIds([]);
      setSelectedMemberIds([]);
      setSimilarity(null);
      setShowCreate(false);
      setSelectedDetail(created);
      setNotice(
        created.status === "pending_validation"
          ? `Idée « ${created.title} » enregistrée (paternité horodatée) et envoyée en file de validation manager.`
          : `Initiative « ${created.title} » publiée (statut : ${created.status_label}).`,
      );
      await loadList();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [
    title,
    publicSummary,
    fullDescription,
    visibility,
    selectedGroupIds,
    initialStatus,
    departmentId,
    selectedSkillIds,
    selectedMemberIds,
    loadList,
  ]);

  const changeStatus = useCallback(
    async (id: string, nextStatus: InitiativeStatus, archiveReason?: string) => {
      setError(null);
      setNotice(null);
      try {
        const updated = await initiativesService.update(id, {
          status: nextStatus,
          archive_reason: archiveReason ?? null,
        });
        setSelectedDetail(updated);
        setNotice(`Statut mis à jour : ${updated.status_label}.`);
        await loadList();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadList],
  );

  const mergeInto = useCallback(
    async (sourceId: string, targetId: string, notes: string) => {
      setError(null);
      setNotice(null);
      try {
        const merged = await initiativesService.merge(sourceId, targetId, notes.trim() || null);
        setSelectedDetail(merged);
        setNotice(
          `Fusion effectuée dans « ${merged.title} ». La paternité initiale a été conservée en co-initiateur.`,
        );
        await loadList();
      } catch (err) {
        setError(getErrorMessage(err));
      }
    },
    [loadList],
  );

  return {
    items,
    departments,
    skills,
    groups,
    directory,
    statusFilter,
    setStatusFilter,
    departmentFilter,
    setDepartmentFilter,
    visibilityFilter,
    setVisibilityFilter,
    searchFilter,
    setSearchFilter,
    showCreate,
    setShowCreate,
    title,
    setTitle,
    publicSummary,
    setPublicSummary,
    fullDescription,
    setFullDescription,
    visibility,
    setVisibility,
    selectedGroupIds,
    setSelectedGroupIds,
    initialStatus,
    setInitialStatus,
    departmentId,
    setDepartmentId,
    selectedSkillIds,
    setSelectedSkillIds,
    selectedMemberIds,
    setSelectedMemberIds,
    similarity,
    simLoading,
    selectedDetail,
    setSelectedDetail,
    criticalFriends,
    loading,
    error,
    notice,
    openDetail,
    loadCriticalFriends,
    createInitiative,
    changeStatus,
    mergeInto,
  };
}
