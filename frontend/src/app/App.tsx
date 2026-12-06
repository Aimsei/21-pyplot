import { useCallback, useEffect, useState } from "react";
import { AdminConfigPage } from "../features/admin_config/pages/AdminConfigPage";
import { AskPage } from "../features/ask_routing/pages/AskPage";
import { CompareAclPage } from "../features/ask_routing/pages/CompareAclPage";
import { InitiativesPage } from "../features/initiatives/pages/InitiativesPage";
import { ManagerPage } from "../features/manager_workspace/pages/ManagerPage";
import { ProfilePage } from "../features/profile_shield/pages/ProfilePage";
import { FeedbackPage } from "../features/rerouting_feedback/pages/FeedbackPage";
import { Alert } from "../shared/components/Alert";
import type { SearchLatencyMetrics } from "../shared/components/AirGappedBadge";
import { ToastProvider } from "../shared/components/ToastProvider";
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
  const [route, setRoute] = useState<AppRoute>(() => parseRoute(window.location.pathname));
  const [searchMetrics, setSearchMetrics] = useState<SearchLatencyMetrics | null>(null);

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

  if (cfgLoading) {
    return <main className="app-main">Chargement de la configuration runtime…</main>;
  }
  if (cfgError || !config) {
    return (
      <main className="app-main">
        <Alert tone="error">
          Impossible de charger la configuration runtime : {cfgError ?? "indisponible"}.
        </Alert>
        <button type="button" onClick={() => void reloadCfg()}>
          Réessayer
        </button>
      </main>
    );
  }
  if (authLoading) {
    return <main className="app-main">Initialisation de la session…</main>;
  }
  if (authError || !user) {
    return (
      <main className="app-main">
        <Alert tone="error">
          Authentification requise ou base non initialisée : {authError ?? "utilisateur absent"}.
        </Alert>
        <button type="button" onClick={() => void refreshUser()}>
          Réessayer
        </button>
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
      searchMetrics={searchMetrics}
    >
      {/* `key={user.id}` recharge proprement l'état filtré ACL à chaque changement d'utilisateur dev */}
      <div key={user.id}>
        {effectiveRoute === "ask" && (
          <AskPage
            onOpenFeedback={() => navigate("feedback")}
            onSearchMetrics={setSearchMetrics}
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
