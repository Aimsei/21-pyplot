import { apiRequest } from '@/shared/services/apiClient'
import type { UserSkillOut } from '@/shared/types/api'

export function listMySkills(): Promise<UserSkillOut[]> {
  return apiRequest<UserSkillOut[]>('/skills/me')
}

export function claimSkill(skill_name: string, proficiency_level = 3): Promise<UserSkillOut> {
  return apiRequest<UserSkillOut>('/skills/claim', {
    method: 'POST',
    body: { skill_name, proficiency_level },
  })
}

export function actOnSkill(skillId: string, action: 'validate' | 'mask'): Promise<void> {
  return apiRequest<void>(`/skills/${skillId}/action`, { method: 'POST', body: { action } })
}
