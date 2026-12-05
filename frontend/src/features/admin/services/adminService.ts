import { apiRequest } from '@/shared/services/apiClient'

export interface RuntimeConfigView {
  content_hash: string
  config: Record<string, unknown>
}

export function getRuntimeConfig(): Promise<RuntimeConfigView> {
  return apiRequest<RuntimeConfigView>('/admin/config/runtime')
}

export function purgeGdpr(): Promise<Record<string, number>> {
  return apiRequest<Record<string, number>>('/admin/compliance/purge-gdpr', { method: 'POST' })
}

export function runMaintenance(): Promise<Record<string, number>> {
  return apiRequest<Record<string, number>>('/admin/compliance/maintenance', { method: 'POST' })
}
