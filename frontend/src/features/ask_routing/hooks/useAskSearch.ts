import { useMutation } from '@tanstack/react-query'
import { searchExperts } from '../services/askService'
import type { AskSearchIn } from '@/shared/types/api'

export function useAskSearch() {
  return useMutation({
    mutationFn: (payload: AskSearchIn) => searchExperts(payload),
  })
}
