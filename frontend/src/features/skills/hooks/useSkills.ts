import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { addSkill, listMySkills, listSkillCatalogue, updateSkill } from '../services/skillsService'

export function useSkillCatalogue() {
  return useQuery({ queryKey: ['skillCatalogue'], queryFn: listSkillCatalogue })
}

export function useMySkills() {
  return useQuery({ queryKey: ['mySkills'], queryFn: listMySkills })
}

export function useAddSkill() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ skillId, level }: { skillId: string; level: number }) => addSkill(skillId, level),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['mySkills'] })
      qc.invalidateQueries({ queryKey: ['profile'] })
    },
  })
}

export function useUpdateSkill() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({
      userSkillId,
      payload,
    }: {
      userSkillId: string
      payload: { is_validated_by_user?: boolean; is_hidden_by_user?: boolean; proficiency_level?: number }
    }) => updateSkill(userSkillId, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['mySkills'] })
      qc.invalidateQueries({ queryKey: ['profile'] })
    },
  })
}
