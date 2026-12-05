import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createInitiative, listInitiatives } from '../services/initiativesService'

export function useInitiatives(status?: string) {
  return useQuery({
    queryKey: ['initiatives', status ?? 'all'],
    queryFn: () => listInitiatives(status),
  })
}

export function useCreateInitiative() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: createInitiative,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['initiatives'] }),
  })
}
