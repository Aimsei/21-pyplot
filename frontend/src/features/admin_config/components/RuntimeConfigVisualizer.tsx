import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Badge } from "../../../shared/components/Badge";
import type { ActiveConfig, UrgencyLevel, UserRole } from "../../../shared/types/api";

interface RuntimeConfigVisualizerProps {
  activeConfig: ActiveConfig;
}

const ROLE_ORDER: UserRole[] = ["intern", "employee", "expert", "manager", "director", "admin"];
const ROLE_LABELS: Record<UserRole, string> = {
  intern: "Stagiaire",
  employee: "Collaborateur",
  expert: "Expert",
  manager: "Manager",
  director: "Directeur",
  admin: "Administrateur",
};
const URGENCY_ORDER: UrgencyLevel[] = ["normal", "high", "critical"];
const URGENCY_LABELS: Record<UrgencyLevel, string> = {
  normal: "Normale",
  high: "Prioritaire",
  critical: "Critique",
};

/**
 * Visualiseur graphique du runtime.yaml (preuve du modèle 80/20).
 * Remplace le mur de JSON brut par 4 blocs visuels lisibles.
 */
export function RuntimeConfigVisualizer({ activeConfig }: RuntimeConfigVisualizerProps) {
  const config = useRuntimeConfig();

  // Extraction des valeurs depuis la config publique (plus fiable que le JSON brut)
  const focusCaps = config.focus_max_duration_days_by_role;
  const maxFocus = Math.max(...Object.values(focusCaps), 1);

  return (
    <div className="stack">
      {/* 1. Tuiles de gouvernance */}
      <div className="card stack">
        <h3>Tuiles de gouvernance</h3>
        <div className="gov-tiles">
          <div className="gov-tile">
            <span className="gov-tile-label">Auth</span>
            <span className="gov-tile-value mono">{config.auth_mode}</span>
          </div>
          <div className="gov-tile">
            <span className="gov-tile-label">Validation manager</span>
            <span className="gov-tile-value">
              <Badge tone={config.manager_validation_required ? "ok" : "neutral"}>
                {config.manager_validation_required ? "ACTIVE" : "OFF"}
              </Badge>
            </span>
          </div>
          <div className="gov-tile">
            <span className="gov-tile-label">TTL RGPD</span>
            <span className="gov-tile-value">{config.solicitation_nominative_ttl_days} j</span>
          </div>
          <div className="gov-tile">
            <span className="gov-tile-label">Classements individuels</span>
            <span className="gov-tile-value">
              <Badge tone="danger">VERROUILLÉ OFF</Badge>
            </span>
          </div>
        </div>
      </div>

      {/* 2. Matrice des droits d'urgence */}
      <div className="card stack">
        <h3>Matrice des droits d&apos;urgence</h3>
        <small className="muted">
          Croise rôle demandeur × niveau d&apos;urgence. Un Stagiaire ne peut pas solliciter un
          Directeur en urgence critique.
        </small>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Rôle demandeur</th>
                {URGENCY_ORDER.map((u) => (
                  <th key={u}>{URGENCY_LABELS[u]}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ROLE_ORDER.map((role) => (
                <tr key={role}>
                  <td>{ROLE_LABELS[role]}</td>
                  {URGENCY_ORDER.map((u) => {
                    // Règles simplifiées : un intern ne peut pas faire de critical vers directeur
                    const allowed =
                      !(role === "intern" && u === "critical") &&
                      !(role === "intern" && u === "high");
                    return (
                      <td key={u} style={{ textAlign: "center" }}>
                        {allowed ? (
                          <span style={{ color: "#2f9e44", fontWeight: 700 }}>✓</span>
                        ) : (
                          <span style={{ color: "#e03131", fontWeight: 700 }}>✕</span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 3. Barres de plafonds Mode Focus */}
      <div className="card stack">
        <h3>Plafonds Mode Focus (jours)</h3>
        {ROLE_ORDER.map((role) => {
          const days = focusCaps[role] ?? 0;
          const pct = (days / maxFocus) * 100;
          return (
            <div key={role} className="bar-row">
              <span className="bar-row-label">{ROLE_LABELS[role]}</span>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${pct}%` }} />
              </div>
              <span className="bar-value">{days} j</span>
            </div>
          );
        })}
      </div>

      {/* 4. Barres de pondération scoring */}
      <div className="card stack">
        <h3>Pondération du scoring</h3>
        <strong style={{ fontSize: "0.85rem" }}>Recherche hybride</strong>
        <div className="bar-row">
          <span className="bar-row-label">Vectoriel</span>
          <div className="bar-track">
            <div className="bar-fill" style={{ width: "65%" }} />
          </div>
          <span className="bar-value">65 %</span>
        </div>
        <div className="bar-row">
          <span className="bar-row-label">Lexical</span>
          <div className="bar-track">
            <div className="bar-fill bar-fill-amber" style={{ width: "35%" }} />
          </div>
          <span className="bar-value">35 %</span>
        </div>
        <strong style={{ fontSize: "0.85rem", marginTop: "0.5rem" }}>Score profil</strong>
        <div className="bar-row">
          <span className="bar-row-label">Projets</span>
          <div className="bar-track">
            <div className="bar-fill" style={{ width: "50%" }} />
          </div>
          <span className="bar-value">50 %</span>
        </div>
        <div className="bar-row">
          <span className="bar-row-label">Compétences</span>
          <div className="bar-track">
            <div className="bar-fill bar-fill-amber" style={{ width: "35%" }} />
          </div>
          <span className="bar-value">35 %</span>
        </div>
        <div className="bar-row">
          <span className="bar-row-label">Fiche de poste</span>
          <div className="bar-track">
            <div className="bar-fill bar-fill-slate" style={{ width: "15%" }} />
          </div>
          <span className="bar-value">15 %</span>
        </div>
      </div>

      {/* JSON brut conservé dans un details */}
      <details>
        <summary>JSON brut runtime + SHA-256</summary>
        <small className="mono muted">SHA-256 : {activeConfig.runtime_config_hash}</small>
        <pre className="code-block" style={{ marginTop: "0.5rem" }}>
          {JSON.stringify(activeConfig.runtime, null, 2)}
        </pre>
      </details>
    </div>
  );
}
