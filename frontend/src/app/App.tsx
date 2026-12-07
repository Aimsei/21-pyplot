import { useCallback, useEffect, useState } from "react";
import { AdminConfigPage } from "../features/admin_config/pages/AdminConfigPage";
import { AskPage } from "../features/ask_routing/pages/AskPage";
import { CompareAclPage } from "../features/ask_routing/pages/CompareAclPage";
import { InitiativesPage } from "../features/initiatives/pages/InitiativesPage";
import { ManagerPage } from "../features/manager_workspace/pages/ManagerPage";
import { ProfilePage } from "../features/profile_shield/pages/ProfilePage";
import { FeedbackPage } from "../features/rerouting_feedback/pages/FeedbackPage";
import { Alert } from "../shared/components/Alert";
import { ApixLogo } from "../shared/components/ApixLogo";
import { ToastProvider } from "../shared/components/ToastProvider";
import { useSidebarBadges } from "../shared/hooks/useSidebarBadges";
import { useTheme } from "../shared/hooks/useTheme";
import { normalizeBasePrefix } from "../shared/services/apiClient";
import { Layout, type AppRoute } from "./Layout";
import { AuthProvider, useAuth } from "./providers/AuthProvider";
import {
  RuntimeConfigProvider,
  useRuntimeConfigState,
} from "./providers/RuntimeConfigProvider";

const BASE_PATH = import.meta.env.BASE_URL.replace(/\/$/, "");

const ROUTE_PATHS: Record<AppRoute, string> = {
  ask: "/",
  feedback: "/feedback",
  initiatives: "/initiatives",
  profile: "/profile",
  manager: "/manager",
  admin: "/admin",
  compareAcl: "/compare-acl",
};

const BASE_PREFIX = normalizeBasePrefix(import.meta.env.BASE_URL);

function stripBase(pathname: string): string {
  if (BASE_PREFIX && pathname.startsWith(BASE_PREFIX)) {
    const rest = pathname.slice(BASE_PREFIX.length);
    return rest.startsWith("/") ? rest : `/${rest}`;
  }
  return pathname;
}

function withBase(routePath: string): string {
  if (!BASE_PREFIX) return routePath;
  return routePath === "/" ? `${BASE_PREFIX}/` : `${BASE_PREFIX}${routePath}`;
}

function parseRoute(pathname: string): AppRoute {
  const rel = pathname.startsWith(`${BASE_PATH}/`) ? pathname.slice(BASE_PATH.length) : pathname;
  if (rel.startsWith("/compare-acl")) return "compareAcl";
  if (rel.startsWith("/feedback")) return "feedback";
  if (rel.startsWith("/initiatives")) return "initiatives";
  if (rel.startsWith("/profile")) return "profile";
  if (rel.startsWith("/manager")) return "manager";
  if (rel.startsWith("/admin")) return "admin";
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

  const badges = useSidebarBadges(
    user?.id,
    Boolean(user?.is_manager_or_admin),
    `${user?.id ?? ""}:${route}`,
  );

  // Titre onglet navigateur piloté dynamiquement par la config build/runtime
  useEffect(() => {
    if (config?.app_title) {
      document.title = `${config.app_title} · ${config.organization_name}`;
    }
  }, [config?.app_title, config?.organization_name]);

  useEffect(() => {
    const onPop = () => setRoute(parseRoute(window.location.pathname));
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const navigate = useCallback((next: AppRoute) => {
    const target = `${BASE_PATH}${ROUTE_PATHS[next]}`;
    if (window.location.pathname !== target) {
      window.history.pushState(null, "", target);
    }
    setRoute(next);
  }, []);

  if (cfgLoading) {
    return (
      <main className="app-main-centered stack">
        <ApixLogo size={36} />
        <p className="muted">Chargement de la configuration…</p>
      </main>
    );
  }
  if (cfgError || !config) {
    return (
      <main className="app-main-centered stack">
        <ApixLogo size={36} />
        <Alert tone="error">
          Impossible de charger la configuration : {cfgError ?? "indisponible"}.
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
      onSwitchDevUser={(uid) => void switchDevUser(uid)}
      badges={badges}
      theme={theme}
      onToggleTheme={toggleTheme}
    >
      {/* `key={user.id}` recharge proprement l'état filtré à chaque changement de profil */}
      <div key={user.id}>
        {effectiveRoute === "ask" && <AskPage onOpenFeedback={() => navigate("feedback")} />}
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
