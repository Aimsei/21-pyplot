import { apiRequest } from '@/shared/services/apiClient'
import type { InitiativeOut } from '@/shared/types/api'

export function listInitiatives(status?: string): Promise<InitiativeOut[]> {
  return apiRequest<InitiativeOut[]>('/initiatives', { query: { status } })
}

export function createInitiative(payload: {
  title: string
  public_summary: string
  full_description?: string
  visibility: string
  department_id: string
}): Promise<InitiativeOut> {
  return apiRequest<InitiativeOut>('/initiatives', { method: 'POST', body: payload })
}
