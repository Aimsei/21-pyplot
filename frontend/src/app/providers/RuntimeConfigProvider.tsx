// Pont de compatibilité : expose la config runtime publique sous l'interface
// attendue par les features portées depuis main.
import { useConfig } from '../providers'
import type { PublicRuntimeConfig } from '@/shared/types/api'

export function useRuntimeConfig(): PublicRuntimeConfig {
  const { config } = useConfig()
  if (!config) {
    throw new Error('useRuntimeConfig doit être utilisé après chargement de la config runtime.')
  }
  return config
}

export function useRuntimeConfigState(): { config: PublicRuntimeConfig | null } {
  const { config } = useConfig()
  return { config }
}
