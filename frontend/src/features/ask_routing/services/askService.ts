import { apiRequest } from '@/shared/services/apiClient'
import type { AskSearchIn, AskSearchOut } from '@/shared/types/api'

export function searchExperts(payload: AskSearchIn): Promise<AskSearchOut> {
  return apiRequest<AskSearchOut>('/search/experts', { method: 'POST', body: payload })
}
