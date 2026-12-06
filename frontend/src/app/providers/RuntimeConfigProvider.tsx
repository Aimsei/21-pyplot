import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { apiRequest, getErrorMessage } from "../../shared/services/apiClient";
import type { PublicRuntimeConfig } from "../../shared/types/api";

interface RuntimeConfigContextValue {
  config: PublicRuntimeConfig | null;
  loading: boolean;
  error: string | null;
  reload: () => Promise<void>;
}

const RuntimeConfigContext = createContext<RuntimeConfigContextValue | null>(null);

export function RuntimeConfigProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<PublicRuntimeConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<PublicRuntimeConfig>("/config/public");
      setConfig(data);
      document.title = `${data.app_title} · ${data.organization_name}`;
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <RuntimeConfigContext.Provider value={{ config, loading, error, reload: load }}>
      {children}
    </RuntimeConfigContext.Provider>
  );
}

export function useRuntimeConfig(): PublicRuntimeConfig {
  const ctx = useContext(RuntimeConfigContext);
  if (!ctx || !ctx.config) {
    throw new Error("useRuntimeConfig doit être utilisé après chargement de la config runtime.");
  }
  return ctx.config;
}

export function useRuntimeConfigState(): RuntimeConfigContextValue {
  const ctx = useContext(RuntimeConfigContext);
  if (!ctx) {
    throw new Error("RuntimeConfigProvider manquant.");
  }
  return ctx;
}
