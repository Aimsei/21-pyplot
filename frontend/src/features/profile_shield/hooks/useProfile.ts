import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../../../shared/services/apiClient";
import { addDaysDateInput, toDateInputValue } from "../../../shared/services/formatters";
import { referenceService } from "../../../shared/services/referenceService";
import type { AvailabilityStatus, Skill, UserProfile } from "../../../shared/types/api";
import { profileService } from "../services/profileService";

export function useProfile() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [catalog, setCatalog] = useState<Skill[]>([]);
  const [availability, setAvailability] = useState<AvailabilityStatus>("open");
  const [focusUntilDate, setFocusUntilDate] = useState("");
  const [weeklyQuota, setWeeklyQuota] = useState(5);
  const [isVolunteer, setIsVolunteer] = useState(false);

  const [newSkillId, setNewSkillId] = useState("");
  const [newSkillLevel, setNewSkillLevel] = useState(3);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [me, skills] = await Promise.all([
        profileService.getMe(),
        referenceService.listSkills(),
      ]);
      setProfile(me);
      setCatalog(skills);
      setAvailability(me.availability_status);
      setFocusUntilDate(
        me.focus_until
          ? toDateInputValue(me.focus_until)
          : addDaysDateInput(Math.min(me.default_focus_days, me.max_focus_days_for_role)),
      );
      setWeeklyQuota(me.weekly_quota_max);
      setIsVolunteer(me.is_volunteer_reviewer);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const saveAvailability = useCallback(async () => {
    setError(null);
    setNotice(null);
    try {
      const focusIso =
        availability === "focus" && focusUntilDate
          ? new Date(`${focusUntilDate}T23:59:00Z`).toISOString()
          : null;
      const updated = await profileService.updateAvailability({
        availability_status: availability,
        focus_until: focusIso,
        weekly_quota_max: weeklyQuota,
        is_volunteer_reviewer: isVolunteer,
      });
      setProfile(updated);
      setNotice("Paramètres de disponibilité et du bouclier enregistrés.");
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [availability, focusUntilDate, weeklyQuota, isVolunteer]);

  const toggleValidateSkill = useCallback(async (skillId: string, validated: boolean) => {
    setError(null);
    setNotice(null);
    try {
      await profileService.updateSkill(skillId, { is_validated_by_user: validated });
      setNotice(validated ? "Compétence validée en 1 clic." : "Validation retirée.");
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [load]);

  const toggleHideSkill = useCallback(async (skillId: string, hidden: boolean) => {
    setError(null);
    setNotice(null);
    try {
      await profileService.updateSkill(skillId, { is_hidden_by_user: hidden });
      setNotice(
        hidden
          ? "Compétence masquée : elle est immédiatement exclue du moteur de recherche."
          : "Compétence de nouveau visible dans le moteur de recherche.",
      );
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [load]);

  const addSkill = useCallback(async () => {
    if (!newSkillId) return;
    setError(null);
    setNotice(null);
    try {
      await profileService.addSkill(newSkillId, newSkillLevel);
      setNewSkillId("");
      setNewSkillLevel(3);
      setNotice("Compétence ajoutée à votre profil.");
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [newSkillId, newSkillLevel, load]);

  const ownedSkillIds = new Set(profile?.skills.map((s) => s.skill_id) ?? []);
  const availableToAdd = catalog.filter((s) => !ownedSkillIds.has(s.id));

  return {
    profile,
    availableToAdd,
    availability,
    setAvailability,
    focusUntilDate,
    setFocusUntilDate,
    weeklyQuota,
    setWeeklyQuota,
    isVolunteer,
    setIsVolunteer,
    newSkillId,
    setNewSkillId,
    newSkillLevel,
    setNewSkillLevel,
    loading,
    error,
    notice,
    saveAvailability,
    toggleValidateSkill,
    toggleHideSkill,
    addSkill,
  };
}
