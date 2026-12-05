import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { actOnSkill, claimSkill, listMySkills } from '../services/skillsService'

export function useMySkills() {
  return useQuery({ queryKey: ['mySkills'], queryFn: listMySkills })
}

export function useClaimSkill() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ name, level }: { name: string; level: number }) => claimSkill(name, level),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['mySkills'] }),
  })
}

export function useSkillAction() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ skillId, action }: { skillId: string; action: 'validate' | 'mask' }) =>
      actOnSkill(skillId, action),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['mySkills'] }),
  })
}
