import { useCallback, useEffect, useState } from "react";
import { AdminConfigPage } from "../features/admin_config/pages/AdminConfigPage";
import { AskPage } from "../features/ask_routing/pages/AskPage";
import { CompareAclPage } from "../features/ask_routing/pages/CompareAclPage";
import { InitiativesPage } from "../features/initiatives/pages/InitiativesPage";
import { ManagerPage } from "../features/manager_workspace/pages/ManagerPage";
import { ProfilePage } from "../features/profile_shield/pages/ProfilePage";
import { FeedbackPage } from "../features/rerouting_feedback/pages/FeedbackPage";
import type { SearchLatencyMetrics } from "../shared/components/AirGappedBadge";
import { Alert } from "../shared/components/Alert";
import { ApixLogo } from "../shared/components/ApixLogo";
import { ToastProvider } from "../shared/components/ToastProvider";
import { useSidebarBadges } from "../shared/hooks/useSidebarBadges";
import { useTheme } from "../shared/hooks/useTheme";
import { Layout, type AppRoute } from "./Layout";
import { AuthProvider, useAuth } from "./providers/AuthProvider";
import {
  RuntimeConfigProvider,
  useRuntimeConfigState,
} from "./providers/RuntimeConfigProvider";

const ROUTE_PATHS: Record<AppRoute, string> = {
  ask: "/",
  feedback: "/feedback",
  initiatives: "/initiatives",
  profile: "/profile",
  manager: "/manager",
  admin: "/admin",
  compareAcl: "/compare-acl",
};

function parseRoute(pathname: string): AppRoute {
  if (pathname.startsWith("/compare-acl")) return "compareAcl";
  if (pathname.startsWith("/feedback")) return "feedback";
  if (pathname.startsWith("/initiatives")) return "initiatives";
  if (pathname.startsWith("/profile")) return "profile";
  if (pathname.startsWith("/manager")) return "manager";
  if (pathname.startsWith("/admin")) return "admin";
  return "ask";
}

function AppContent() {
  const { config, loading: cfgLoading, error: cfgError, reload: reloadCfg } =
    useRuntimeConfigState();
  const {
    user,
    devUsers,
    loading: authLoading,
    error: authError,
    switchDevUser,
    refreshUser,
  } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [route, setRoute] = useState<AppRoute>(() => parseRoute(window.location.pathname));
  const [searchMetrics, setSearchMetrics] = useState<SearchLatencyMetrics | null>(null);
  const [promptFocusTick, setPromptFocusTick] = useState(0);

  const badges = useSidebarBadges(
    user?.id,
    Boolean(user?.is_manager_or_admin),
    `${user?.id ?? ""}:${route}`,
  );

  // Titre onglet navigateur piloté dynamiquement par la config build/runtime
  useEffect(() => {
    if (config?.app_title) {
      document.title = `${config.app_title} — ${config.organization_name}`;
    }
  }, [config?.app_title, config?.organization_name]);

  useEffect(() => {
    const onPop = () => setRoute(parseRoute(window.location.pathname));
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const navigate = useCallback((next: AppRoute) => {
    const target = ROUTE_PATHS[next];
    if (window.location.pathname !== target) {
      window.history.pushState(null, "", target);
    }
    setRoute(next);
  }, []);

  const focusQuickSearch = useCallback(() => {
    navigate("ask");
    setPromptFocusTick((n) => n + 1);
  }, [navigate]);

  // Raccourci clavier global Ctrl+K / Cmd+K → focus immédiat sur le prompt
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        focusQuickSearch();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [focusQuickSearch]);

  if (cfgLoading) {
    return (
      <main className="app-main-centered stack">
        <ApixLogo size={36} />
        <p className="muted">Chargement de la configuration runtime…</p>
      </main>
    );
  }
  if (cfgError || !config) {
    return (
      <main className="app-main-centered stack">
        <ApixLogo size={36} />
        <Alert tone="error">
          Impossible de charger la configuration runtime : {cfgError ?? "indisponible"}.
        </Alert>
        <div>
          <button type="button" className="primary" onClick={() => void reloadCfg()}>
            Réessayer
          </button>
        </div>
      </main>
    );
  }
  if (authLoading) {
    return (
      <main className="app-main-centered stack">
        <ApixLogo title={config.app_title} subtitle={config.organization_name} size={36} />
        <p className="muted">Initialisation de la session…</p>
      </main>
    );
  }
  if (authError || !user) {
    return (
      <main className="app-main-centered stack">
        <ApixLogo title={config.app_title} subtitle={config.organization_name} size={36} />
        <Alert tone="error">
          Authentification requise ou base non initialisée : {authError ?? "utilisateur absent"}.
        </Alert>
        <div>
          <button type="button" className="primary" onClick={() => void refreshUser()}>
            Réessayer
          </button>
        </div>
      </main>
    );
  }

  // Redirige proprement si on bascule en mode dev vers un rôle non manager
  const effectiveRoute: AppRoute =
    (route === "manager" || route === "admin") && !user.is_manager_or_admin ? "ask" : route;

  return (
    <Layout
      config={config}
      user={user}
      devUsers={devUsers}
      activeRoute={effectiveRoute}
      onNavigate={navigate}
      onQuickSearch={focusQuickSearch}
      onSwitchDevUser={(uid) => void switchDevUser(uid)}
      badges={badges}
      theme={theme}
      onToggleTheme={toggleTheme}
      searchMetrics={searchMetrics}
    >
      {/* `key={user.id}` recharge proprement l'état filtré ACL à chaque changement d'utilisateur dev */}
      <div key={user.id}>
        {effectiveRoute === "ask" && (
          <AskPage
            onOpenFeedback={() => navigate("feedback")}
            onSearchMetrics={setSearchMetrics}
            focusTick={promptFocusTick}
          />
        )}
        {effectiveRoute === "feedback" && <FeedbackPage />}
        {effectiveRoute === "initiatives" && <InitiativesPage />}
        {effectiveRoute === "profile" && <ProfilePage />}
        {effectiveRoute === "manager" && <ManagerPage />}
        {effectiveRoute === "admin" && <AdminConfigPage />}
        {effectiveRoute === "compareAcl" && <CompareAclPage />}
      </div>
    </Layout>
  );
}

export function App() {
  return (
    <RuntimeConfigProvider>
      <AuthProvider>
        <ToastProvider>
          <AppContent />
        </ToastProvider>
      </AuthProvider>
    </RuntimeConfigProvider>
  );
}
