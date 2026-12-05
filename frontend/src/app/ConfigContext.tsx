import { useState, useEffect, createContext, useContext, ReactNode } from 'react'
import { apiClient } from '../shared/apiClient'

// Types pour la configuration publique runtime
export interface PublicRuntimeConfig {
  governance: {
    idea_publication_mode: 'manager_validation' | 'open_base'
    confidentiality_levels_enabled: string[]
    status_labels: Record<string, string>
    archive_requires_reason: boolean
  }
  shield: {
    default_weekly_quota: number
    focus_max_duration_days_by_role: Record<string, number>
  }
  compliance: {
    temporary_question_default_ttl_days: number
  }
  messaging_default_tool: string
}

interface ConfigContextType {
  config: PublicRuntimeConfig | null
  loading: boolean
  error: string | null
}

const ConfigContext = createContext<ConfigContextType>({
  config: null,
  loading: true,
  error: null,
})

export function ConfigProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<PublicRuntimeConfig | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    apiClient
      .get<PublicRuntimeConfig>('/api/v1/config/public')
      .then((res) => {
        setConfig(res.data)
        setLoading(false)
      })
      .catch((err) => {
        setError(err.message)
        setLoading(false)
      })
  }, [])

  return (
    <ConfigContext.Provider value={{ config, loading, error }}>
      {children}
    </ConfigContext.Provider>
  )
}

export function useConfig() {
  return useContext(ConfigContext)
}
