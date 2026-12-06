import { useCallback, useEffect, useState } from "react";

export type ThemeMode = "light" | "dark";

const THEME_STORAGE_KEY = "apix_theme_pref";

/** Lit la préférence explicite de l'utilisateur ; le mode clair (`light`) est toujours par défaut. */
export function readInitialTheme(): ThemeMode {
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (saved === "dark" || saved === "light") return saved;
  } catch {
    // Ignore stockage bloqué
  }
  return "light";
}

/**
 * Gère le thème clair / sombre (`data-theme` sur `<html>`).
 * Light mode par défaut ; la préférence n'est persistée que lors d'un clic manuel sur le toggle.
 */
export function useTheme() {
  const [theme, setTheme] = useState<ThemeMode>(readInitialTheme);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => {
      const next: ThemeMode = prev === "dark" ? "light" : "dark";
      try {
        window.localStorage.setItem(THEME_STORAGE_KEY, next);
      } catch {
        // Ignore stockage bloqué
      }
      return next;
    });
  }, []);

  return { theme, toggleTheme };
}
