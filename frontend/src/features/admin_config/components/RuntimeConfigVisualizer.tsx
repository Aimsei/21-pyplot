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
const URGENCY_LABELS: Record<UrgencyLevel, string> = {
  normal: "Normale",
  high: "Prioritaire",
  critical: "Critique",
};

interface ParsedRoleUrgencyRule {
  allowedLevels: UrgencyLevel[];
  maxTargetHierarchyDelta: number | null;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function readNumber(obj: Record<string, unknown> | null, key: string, fallback: number): number {
  const raw = obj?.[key];
  return typeof raw === "number" && Number.isFinite(raw) ? raw : fallback;
}

function parseRoleUrgencyRules(
  runtime: Record<string, unknown>,
): Record<UserRole, ParsedRoleUrgencyRule> {
  const urgency = asRecord(runtime.urgency);
  const roleRules = asRecord(urgency?.role_rules);
  const result = {} as Record<UserRole, ParsedRoleUrgencyRule>;

  for (const role of ROLE_ORDER) {
    const entry = asRecord(roleRules?.[role]);
    const rawLevels = entry?.allowed_levels;
    const allowedLevels = Array.isArray(rawLevels)
      ? rawLevels.filter(
          (lvl): lvl is UrgencyLevel => lvl === "normal" || lvl === "high" || lvl === "critical",
        )
      : [];
    const rawDelta = entry?.max_target_hierarchy_delta;
    result[role] = {
      allowedLevels,
      maxTargetHierarchyDelta:
        typeof rawDelta === "number" && Number.isFinite(rawDelta) ? rawDelta : null,
    };
  }
  return result;
}

function formatWeightPercent(weight: number): string {
  return `${Math.round(weight * 100)} %`;
}

/**
 * Visualiseur graphique du `runtime.yaml` (preuve dynamique du modèle 80/20).
 * Lit toutes les pondérations et la matrice d'urgence directement depuis `activeConfig.runtime`.
 */
export function RuntimeConfigVisualizer({ activeConfig }: RuntimeConfigVisualizerProps) {
  const config = useRuntimeConfig();

  const focusCaps = config.focus_max_duration_days_by_role;
  const maxFocus = Math.max(...Object.values(focusCaps), 1);

  const urgencyLevels: UrgencyLevel[] =
    config.urgency_levels.length > 0 ? config.urgency_levels : ["normal", "high", "critical"];
  const roleRules = parseRoleUrgencyRules(activeConfig.runtime);

  const scoring = asRecord(activeConfig.runtime.scoring);
  const hybrid = asRecord(scoring?.hybrid_weights);
  const sources = asRecord(scoring?.source_weights);

  const vectorWeight = readNumber(hybrid, "vector", 0.65);
  const lexicalWeight = readNumber(hybrid, "lexical", 0.35);
  const initiativesWeight = readNumber(sources, "initiatives", 0.5);
  const skillsWeight = readNumber(sources, "skills", 0.35);
  const jobWeight = readNumber(sources, "job_description", 0.15);

  const compliance = asRecord(activeConfig.runtime.compliance);
  const exposeIndividualRankings = compliance?.expose_individual_rankings === true;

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
            <span className="gov-tile-label">Cooldown Focus</span>
            <span className="gov-tile-value">
              {config.focus_cooldown_days > 0 ? `${config.focus_cooldown_days} j` : "Aucun"}
            </span>
          </div>
          <div className="gov-tile">
            <span className="gov-tile-label">Classements individuels</span>
            <span className="gov-tile-value">
              <Badge tone={exposeIndividualRankings ? "warn" : "danger"}>
                {exposeIndividualRankings ? "ACTIF" : "VERROUILLÉ OFF"}
              </Badge>
            </span>
          </div>
        </div>
      </div>

      {/* 2. Matrice des droits d'urgence (lue dynamiquement depuis runtime.yaml) */}
      <div className="card stack">
        <h3>Matrice des droits d&apos;urgence</h3>
        <small className="muted">
          Lue depuis <code>urgency.role_rules</code> ({config.urgency_enabled ? "active" : "désactivée"}
          {config.require_reason_for_critical ? " · motif obligatoire en critique" : ""}).
        </small>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Rôle demandeur</th>
                {urgencyLevels.map((u) => (
                  <th key={u}>{URGENCY_LABELS[u]}</th>
                ))}
                <th>Écart hiérarchique max</th>
              </tr>
            </thead>
            <tbody>
              {ROLE_ORDER.map((role) => {
                const rule = roleRules[role];
                return (
                  <tr key={role}>
                    <td>{ROLE_LABELS[role]}</td>
                    {urgencyLevels.map((u) => {
                      const allowed = rule.allowedLevels.includes(u);
                      return (
                        <td key={u} style={{ textAlign: "center" }}>
                          {allowed ? (
                            <span
                              style={{ color: "#2f9e44", fontWeight: 700 }}
                              aria-label="Autorisé"
                            >
                              ✓
                            </span>
                          ) : (
                            <span
                              style={{ color: "#e03131", fontWeight: 700 }}
                              aria-label="Refusé"
                            >
                              ✕
                            </span>
                          )}
                        </td>
                      );
                    })}
                    <td className="mono" style={{ textAlign: "center" }}>
                      {rule.maxTargetHierarchyDelta !== null
                        ? `+${rule.maxTargetHierarchyDelta}`
                        : "—"}
                    </td>
                  </tr>
                );
              })}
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

      {/* 4. Barres de pondération scoring (lues dynamiquement depuis runtime.yaml) */}
      <div className="card stack">
        <h3>Pondération du scoring</h3>
        <strong style={{ fontSize: "0.85rem" }}>Recherche hybride</strong>
        <div className="bar-row">
          <span className="bar-row-label">Vectoriel</span>
          <div className="bar-track">
            <div
              className="bar-fill"
              style={{ width: `${Math.max(0, Math.min(100, vectorWeight * 100))}%` }}
            />
          </div>
          <span className="bar-value">{formatWeightPercent(vectorWeight)}</span>
        </div>
        <div className="bar-row">
          <span className="bar-row-label">Lexical</span>
          <div className="bar-track">
            <div
              className="bar-fill bar-fill-amber"
              style={{ width: `${Math.max(0, Math.min(100, lexicalWeight * 100))}%` }}
            />
          </div>
          <span className="bar-value">{formatWeightPercent(lexicalWeight)}</span>
        </div>
        <strong style={{ fontSize: "0.85rem", marginTop: "0.5rem" }}>Score profil</strong>
        <div className="bar-row">
          <span className="bar-row-label">Projets</span>
          <div className="bar-track">
            <div
              className="bar-fill"
              style={{ width: `${Math.max(0, Math.min(100, initiativesWeight * 100))}%` }}
            />
          </div>
          <span className="bar-value">{formatWeightPercent(initiativesWeight)}</span>
        </div>
        <div className="bar-row">
          <span className="bar-row-label">Compétences</span>
          <div className="bar-track">
            <div
              className="bar-fill bar-fill-amber"
              style={{ width: `${Math.max(0, Math.min(100, skillsWeight * 100))}%` }}
            />
          </div>
          <span className="bar-value">{formatWeightPercent(skillsWeight)}</span>
        </div>
        <div className="bar-row">
          <span className="bar-row-label">Fiche de poste</span>
          <div className="bar-track">
            <div
              className="bar-fill bar-fill-slate"
              style={{ width: `${Math.max(0, Math.min(100, jobWeight * 100))}%` }}
            />
          </div>
          <span className="bar-value">{formatWeightPercent(jobWeight)}</span>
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
