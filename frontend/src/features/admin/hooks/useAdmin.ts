import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getRuntimeConfig, purgeGdpr, runMaintenance } from '../services/adminService'

export function useRuntimeConfig() {
  return useQuery({ queryKey: ['runtimeConfig'], queryFn: getRuntimeConfig })
}

export function usePurgeGdpr() {
  return useMutation({ mutationFn: purgeGdpr })
}

export function useMaintenance() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: runMaintenance,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['runtimeConfig'] }),
  })
}
