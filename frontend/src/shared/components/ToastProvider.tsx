import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

interface Toast {
  id: number;
  message: string;
  tone: "ok" | "error" | "info";
}

interface ToastContextValue {
  push: (message: string, tone?: "ok" | "error" | "info") => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);
const MAX_VISIBLE_TOASTS = 3;

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used within ToastProvider");
  return ctx;
}

/**
 * Provider de toasts discrets en bas à droite (aria-live="polite", fermeture auto 4 s).
 * La valeur de contexte est mémoïsée pour éviter toute boucle de re-rendu dans les `useEffect`.
 */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const timersRef = useRef<Set<number>>(new Set());
  const nextIdRef = useRef(1);

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      for (const t of timers) {
        window.clearTimeout(t);
      }
      timers.clear();
    };
  }, []);

  const push = useCallback((message: string, tone: "ok" | "error" | "info" = "info") => {
    const id = nextIdRef.current++;
    setToasts((prev) => {
      // Évite d'empiler le même message en double simultanément
      const filtered = prev.filter((t) => !(t.message === message && t.tone === tone));
      return [...filtered.slice(-(MAX_VISIBLE_TOASTS - 1)), { id, message, tone }];
    });
    const timer = window.setTimeout(() => {
      timersRef.current.delete(timer);
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
    timersRef.current.add(timer);
  }, []);

  const value = useMemo(() => ({ push }), [push]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-container" aria-live="polite" role="status">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.tone}`}>
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
