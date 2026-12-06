import type { ReactNode } from "react";
import { AirGappedBadge, type SearchLatencyMetrics } from "../shared/components/AirGappedBadge";
import { Badge } from "../shared/components/Badge";
import { roleLabel } from "../shared/services/formatters";
import type { AuthenticatedUser, DevUserOption, PublicRuntimeConfig } from "../shared/types/api";

export type AppRoute = "ask" | "feedback" | "initiatives" | "profile" | "manager" | "admin" | "compareAcl";

interface NavItem {
  id: AppRoute;
  label: string;
  visible: boolean;
}

interface LayoutProps {
  config: PublicRuntimeConfig;
  user: AuthenticatedUser;
  devUsers: DevUserOption[];
  activeRoute: AppRoute;
  onNavigate: (route: AppRoute) => void;
  onSwitchDevUser: (userId: string) => void;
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

export function Layout({
  config,
  user,
  devUsers,
  activeRoute,
  onNavigate,
  onSwitchDevUser,
  searchMetrics,
  children,
}: LayoutProps) {
  const navItems: NavItem[] = [
    { id: "ask", label: "Poser une question", visible: true },
    { id: "feedback", label: "Mes mises en relation", visible: true },
    { id: "initiatives", label: "Projets & Idées", visible: true },
    { id: "profile", label: "Mon profil", visible: true },
    { id: "manager", label: "Espace Manager", visible: user.is_manager_or_admin },
    { id: "admin", label: "Config & Conformité", visible: user.is_manager_or_admin },
  ];

  return (
    <>
      <header className="app-header">
        <div className="app-header-inner">
          <div className="app-brand">
            <strong>{config.app_title}</strong>
            <small className="muted">
              {config.organization_name} · v{config.app_version} · Sans LLM (100 % local)
            </small>
          </div>

          <div className="row">
            {config.auth_mode === "dev_local" && devUsers.length > 0 ? (
              <div className="dev-switcher">
                <label htmlFor="dev-user-select">
                  <Badge tone="warn">Mode démo</Badge>
                </label>
                <select
                  id="dev-user-select"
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
                <button
                  type="button"
                  onClick={() => onNavigate("compareAcl")}
                  title="Comparer 2 habilitations côte à côte (split-screen ACL)"
                >
                  ⚖ Comparer 2 habilitations
                </button>
              </div>
            ) : null}

            <div className="row">
              <span>
                <strong>{user.full_name}</strong> ({roleLabel(user.role)})
              </span>
              <Badge tone="info">{user.department_name}</Badge>
              <small className="muted mono" title="Groupes d'habilitation actifs">
                [{user.group_codes.join(", ")}]
              </small>
            </div>
          </div>
        </div>
      </header>

      <nav className="app-nav" aria-label="Navigation principale">
        <ul>
          {navItems
            .filter((item) => item.visible)
            .map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  aria-current={activeRoute === item.id ? "page" : undefined}
                  onClick={() => onNavigate(item.id)}
                >
                  {item.label}
                </button>
              </li>
            ))}
        </ul>
      </nav>

      <main className="app-main">{children}</main>

      <footer className="app-footer">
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
      </footer>
    </>
  );
}
