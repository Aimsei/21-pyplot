import { apiRequest } from '@/shared/services/apiClient'
import type { Skill, UserProfile, UserSkill } from '@/shared/types/api'

export function listSkillCatalogue(): Promise<Skill[]> {
  return apiRequest<Skill[]>('/skills')
}

export function listMySkills(): Promise<UserSkill[]> {
  return apiRequest<UserProfile>('/profile/me').then((p) => p.skills)
}

export function addSkill(skillId: string, proficiencyLevel = 3): Promise<UserSkill> {
  return apiRequest<UserSkill>('/profile/skills', {
    method: 'POST',
    body: { skill_id: skillId, proficiency_level: proficiencyLevel },
  })
}

export function updateSkill(
  userSkillId: string,
  payload: { is_validated_by_user?: boolean; is_hidden_by_user?: boolean; proficiency_level?: number },
): Promise<UserSkill> {
  return apiRequest<UserSkill>(`/profile/skills/${userSkillId}`, { method: 'PATCH', body: payload })
}
