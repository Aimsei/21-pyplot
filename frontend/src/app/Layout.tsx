import { useEffect, useRef, useState, type ReactNode } from "react";
import { AirGappedBadge, type SearchLatencyMetrics } from "../shared/components/AirGappedBadge";
import { ApixLogo } from "../shared/components/ApixLogo";
import { AvatarHex } from "../shared/components/AvatarHex";
import { Badge } from "../shared/components/Badge";
import { Icon, type IconName } from "../shared/components/Icon";
import type { SidebarBadgeCounts } from "../shared/hooks/useSidebarBadges";
import type { ThemeMode } from "../shared/hooks/useTheme";
import { roleLabel } from "../shared/services/formatters";
import type {
  AuthenticatedUser,
  AvailabilityStatus,
  DevUserOption,
  PublicRuntimeConfig,
} from "../shared/types/api";

export type AppRoute =
  | "ask"
  | "feedback"
  | "initiatives"
  | "profile"
  | "manager"
  | "admin"
  | "compareAcl";

interface NavItem {
  id: AppRoute;
  label: string;
  icon: IconName;
  count?: number;
  highlightCount?: boolean;
  visible: boolean;
}

interface LayoutProps {
  config: PublicRuntimeConfig;
  user: AuthenticatedUser;
  devUsers: DevUserOption[];
  activeRoute: AppRoute;
  onNavigate: (route: AppRoute) => void;
  onQuickSearch: () => void;
  onSwitchDevUser: (userId: string) => void;
  badges: SidebarBadgeCounts;
  theme: ThemeMode;
  onToggleTheme: () => void;
  searchMetrics?: SearchLatencyMetrics | null;
  children: ReactNode;
}

function formatEmbeddingLabel(provider: string, dimension: number): string {
  switch (provider) {
    case "fastembed":
      return `ONNX ${dimension}d`;
    case "sentence_transformers":
      return `Local ${dimension}d`;
    case "hash_local":
      return `Hash local ${dimension}d`;
    default:
      return `${provider} ${dimension}d`;
  }
}

function availabilityShortLabel(status: AvailabilityStatus): string {
  switch (status) {
    case "open":
      return "Disponible";
    case "urgent_only":
      return "Urgences uniquement";
    case "focus":
      return "Mode Focus";
  }
}

export function Layout({
  config,
  user,
  devUsers,
  activeRoute,
  onNavigate,
  onQuickSearch,
  onSwitchDevUser,
  badges,
  theme,
  onToggleTheme,
  searchMetrics,
  children,
}: LayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [aclOpen, setAclOpen] = useState(false);
  const popoverRef = useRef<HTMLDivElement | null>(null);

  const isDemo = config.auth_mode === "dev_local" && devUsers.length > 0;

  useEffect(() => {
    if (!aclOpen) return;
    const onDocClick = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setAclOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setAclOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [aclOpen]);

  const handleNav = (route: AppRoute) => {
    setSidebarOpen(false);
    onNavigate(route);
  };

  const searchItems: NavItem[] = [
    { id: "ask", label: "Poser une question", icon: "search", visible: true },
    {
      id: "feedback",
      label: "Mes échanges",
      icon: "messages",
      count: badges.openExchanges,
      visible: true,
    },
    { id: "initiatives", label: "Projets & Idées", icon: "folder", visible: true },
  ];

  const personalItems: NavItem[] = [
    {
      id: "profile",
      label: "Mon profil",
      icon: "shield",
      count: badges.pendingSkills,
      highlightCount: badges.pendingSkills > 0,
      visible: true,
    },
  ];

  const governanceItems: NavItem[] = [
    {
      id: "manager",
      label: "Espace Manager",
      icon: "users",
      count: badges.pendingIdeas,
      highlightCount: badges.pendingIdeas > 0,
      visible: user.is_manager_or_admin,
    },
    {
      id: "admin",
      label: "Config & Conformité",
      icon: "settings",
      visible: user.is_manager_or_admin,
    },
  ];

  const renderGroup = (heading: string, items: NavItem[]) => {
    const visible = items.filter((item) => item.visible);
    if (visible.length === 0) return null;
    return (
      <div>
        <p className="sidebar-section-title">{heading}</p>
        <ul className="sidebar-list">
          {visible.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                className="sidebar-item-btn"
                aria-current={activeRoute === item.id ? "page" : undefined}
                onClick={() => handleNav(item.id)}
              >
                <span className="sidebar-item-left">
                  <Icon name={item.icon} size={17} />
                  <span className="sidebar-item-text">{item.label}</span>
                </span>
                {item.count && item.count > 0 ? (
                  <span
                    className={`sidebar-counter ${item.highlightCount ? "sidebar-counter-amber" : ""}`.trim()}
                    aria-label={`${item.count} élément(s) en attente`}
                  >
                    {item.count}
                  </span>
                ) : null}
              </button>
            </li>
          ))}
        </ul>
      </div>
    );
  };

  return (
    <>
      <a className="skip-link" href="#main-content">
        Aller au contenu principal
      </a>

      {/* Bandeau Mode Démo isolé visuellement de l'UI de production */}
      {isDemo ? (
        <aside className="demo-banner" aria-label="Barre de démonstration locale">
          <div className="demo-banner-group">
            <span className="demo-banner-pill">Démo</span>
            <label htmlFor="dev-user-select">Vue active :</label>
            <select
              id="dev-user-select"
              className="demo-banner-select"
              aria-label="Changer d'utilisateur de démonstration"
              value={user.id}
              onChange={(e) => onSwitchDevUser(e.target.value)}
            >
              {devUsers.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.full_name} ({roleLabel(opt.role)}) — {opt.demo_hint}
                </option>
              ))}
            </select>
          </div>
          <div className="demo-banner-group">
            <button
              type="button"
              className="demo-banner-btn"
              onClick={() => handleNav("compareAcl")}
              title="Comparer 2 habilitations côte à côte (split-screen ACL)"
            >
              <Icon name="scale" size={14} />
              <span>Double vue ACL</span>
            </button>
            <span className="demo-banner-count">{devUsers.length} profils</span>
          </div>
        </aside>
      ) : null}

      <div className={`app-shell ${isDemo ? "app-shell-with-demo" : ""}`.trim()}>
        {sidebarOpen ? (
          <div
            className="sidebar-backdrop"
            aria-hidden="true"
            onClick={() => setSidebarOpen(false)}
          />
        ) : null}

        <aside
          className={`app-sidebar ${sidebarOpen ? "app-sidebar-open" : ""}`.trim()}
          aria-label="Barre latérale de navigation"
        >
          <div className="sidebar-header">
            <button
              type="button"
              className="sidebar-brand-btn"
              onClick={() => handleNav("ask")}
              aria-label={`${config.app_title} — Accueil`}
            >
              <ApixLogo
                title={config.app_title}
                subtitle={config.organization_name}
                size={30}
              />
            </button>
            <div className="row-nowrap">
              <button
                type="button"
                className="sidebar-theme-btn"
                onClick={onToggleTheme}
                aria-label={theme === "dark" ? "Activer le thème clair" : "Activer le thème sombre"}
                title={theme === "dark" ? "Thème clair" : "Thème sombre"}
              >
                <Icon name={theme === "dark" ? "sun" : "moon"} size={15} />
              </button>
              <button
                type="button"
                className="sidebar-theme-btn sidebar-close-mobile"
                onClick={() => setSidebarOpen(false)}
                aria-label="Fermer le menu"
              >
                <Icon name="x" size={16} />
              </button>
            </div>
          </div>

          <button
            type="button"
            className="sidebar-shortcut-btn"
            onClick={() => {
              setSidebarOpen(false);
              onQuickSearch();
            }}
          >
            <span className="sidebar-shortcut-label">
              <Icon name="search" size={14} />
              <span>Recherche rapide…</span>
            </span>
            <span className="kbd">Ctrl K</span>
          </button>

          <nav className="sidebar-nav" aria-label="Navigation principale">
            {renderGroup("Recherche", searchItems)}
            {renderGroup("Mon espace", personalItems)}
            {renderGroup("Gouvernance", governanceItems)}
          </nav>

          <div className="sidebar-footer" ref={popoverRef}>
            {aclOpen ? (
              <div
                className="sidebar-user-popover stack-sm"
                role="dialog"
                aria-label="Détails de votre session et habilitations ACL"
              >
                <div className="row-between">
                  <strong>{user.full_name}</strong>
                  <Badge tone="info">{roleLabel(user.role)}</Badge>
                </div>
                <small className="muted">{user.department_name}</small>
                {user.job_title ? <small className="text-secondary">{user.job_title}</small> : null}
                <div className="stack-xs">
                  <small className="muted">Groupes d&apos;habilitation actifs :</small>
                  <div className="row">
                    {user.group_codes.map((code) => (
                      <Badge key={code} tone={code === "GRP_ALL" ? "neutral" : "amber"}>
                        <span className="mono">{code}</span>
                      </Badge>
                    ))}
                  </div>
                </div>
                <small className="muted mono">v{config.app_version} · Sans LLM</small>
              </div>
            ) : null}

            <button
              type="button"
              className="sidebar-user-btn"
              aria-expanded={aclOpen}
              onClick={() => setAclOpen((v) => !v)}
              title="Voir vos groupes d'habilitation ACL"
            >
              <AvatarHex name={user.full_name} size="sm" />
              <span className="sidebar-user-meta">
                <span className="sidebar-user-name">{user.full_name}</span>
                <span className="sidebar-user-status">
                  <span className={`status-dot status-dot-${badges.availability}`} aria-hidden="true" />
                  <span>{availabilityShortLabel(badges.availability)}</span>
                </span>
              </span>
              <Icon name="chevron-down" size={14} />
            </button>

            <AirGappedBadge
              appTitle={config.app_title}
              embeddingLabel={formatEmbeddingLabel(
                config.embedding_provider,
                config.embedding_dimension,
              )}
              lastSearchMs={searchMetrics?.lastSearchMs ?? null}
              candidatesEvaluated={searchMetrics?.candidatesEvaluated ?? null}
              questionsAnalyzed={searchMetrics?.questionsAnalyzed ?? null}
            />
          </div>
        </aside>

        <div className="app-content-col">
          <header className="mobile-topbar">
            <button
              type="button"
              className="btn-icon"
              aria-label="Ouvrir la navigation"
              onClick={() => setSidebarOpen(true)}
            >
              <Icon name="menu" size={18} />
            </button>
            <ApixLogo title={config.app_title} size={26} />
            <button
              type="button"
              className="btn-icon"
              aria-label={theme === "dark" ? "Activer le thème clair" : "Activer le thème sombre"}
              onClick={onToggleTheme}
            >
              <Icon name={theme === "dark" ? "sun" : "moon"} size={16} />
            </button>
          </header>

          <main id="main-content" className="app-main" tabIndex={-1}>
            {children}
          </main>
        </div>
      </div>
    </>
  );
}
