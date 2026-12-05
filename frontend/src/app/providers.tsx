import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { apiRequest, setStoredDevUserId } from '@/shared/services/apiClient'
import type { AuthenticatedUser, DevUserOption, PublicRuntimeConfig } from '@/shared/types/api'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60 * 1000,
      retry: 1,
    },
  },
})

// ── Auth context (mode dev_local) ──────────────────────────────────────────
interface AuthContextValue {
  user: AuthenticatedUser | null
  devUsers: DevUserOption[]
  selectDevUser: (id: string | null) => void
  loading: boolean
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthenticatedUser | null>(null)
  const [devUsers, setDevUsers] = useState<DevUserOption[]>([])
  const [loading, setLoading] = useState(true)

  const loadMe = async () => {
    try {
      const me = await apiRequest<AuthenticatedUser>('/auth/me')
      setUser(me)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMe()
    apiRequest<DevUserOption[]>('/auth/dev-users')
      .then(setDevUsers)
      .catch(() => setDevUsers([]))
  }, [])

  const selectDevUser = (id: string | null) => {
    setStoredDevUserId(id)
    loadMe()
  }

  return (
    <AuthContext.Provider value={{ user, devUsers, selectDevUser, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}

// ── Config context (public runtime config) ─────────────────────────────────
interface ConfigContextValue {
  config: PublicRuntimeConfig | null
}

const ConfigContext = createContext<ConfigContextValue | null>(null)

export function ConfigProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<PublicRuntimeConfig | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    apiRequest<PublicRuntimeConfig>('/config/public')
      .then(setConfig)
      .catch((err) => setError(err instanceof Error ? err.message : 'Config indisponible'))
  }, [])

  // Bloque le rendu des enfants tant que la config runtime n'est pas chargée :
  // les features portées depuis main supposent useRuntimeConfig() non-null.
  if (error) {
    return <p style={{ padding: '2rem' }}>Erreur de configuration : {error}</p>
  }
  if (!config) {
    return <p style={{ padding: '2rem' }}>Chargement de la configuration…</p>
  }
  return <ConfigContext.Provider value={{ config }}>{children}</ConfigContext.Provider>
}

export function useConfig(): ConfigContextValue {
  const ctx = useContext(ConfigContext)
  if (!ctx) throw new Error('useConfig must be used within ConfigProvider')
  return ctx
}

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider>
        <AuthProvider>{children}</AuthProvider>
      </ConfigProvider>
    </QueryClientProvider>
  )
}
