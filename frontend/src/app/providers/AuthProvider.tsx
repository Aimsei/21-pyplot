import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  apiRequest,
  getErrorMessage,
  setStoredDevUserId,
} from "../../shared/services/apiClient";
import type { AuthenticatedUser, DevUserOption } from "../../shared/types/api";
import { useRuntimeConfigState } from "./RuntimeConfigProvider";

interface AuthContextValue {
  user: AuthenticatedUser | null;
  devUsers: DevUserOption[];
  loading: boolean;
  error: string | null;
  switchDevUser: (userId: string) => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const { config } = useRuntimeConfigState();
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [devUsers, setDevUsers] = useState<DevUserOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAuth = useCallback(async () => {
    if (!config) return;
    setLoading(true);
    setError(null);
    try {
      const [me, options] = await Promise.all([
        apiRequest<AuthenticatedUser>("/auth/me"),
        config.auth_mode === "dev_local"
          ? apiRequest<DevUserOption[]>("/auth/dev-users")
          : Promise.resolve([]),
      ]);
      setUser(me);
      setDevUsers(options);
    } catch (err) {
      // En mode dev, si l'UUID stocké en localStorage n'existe plus, réinitialise
      setStoredDevUserId(null);
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [config]);

  useEffect(() => {
    void loadAuth();
  }, [loadAuth]);

  const switchDevUser = useCallback(async (userId: string) => {
    setError(null);
    try {
      setStoredDevUserId(userId);
      const switched = await apiRequest<AuthenticatedUser>("/auth/dev-switch", {
        method: "POST",
        body: { user_id: userId },
      });
      setUser(switched);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        devUsers,
        loading,
        error,
        switchDevUser,
        refreshUser: loadAuth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("AuthProvider manquant.");
  }
  return ctx;
}
