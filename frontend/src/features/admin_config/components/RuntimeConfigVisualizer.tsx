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

function formatWeightPercent(weight: number): string {
  return `${Math.round(weight * 100)} %`;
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

/**
 * Synthèse lisible de la configuration active (100 % compatible CSP stricte).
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
      {/* Synthèse rapide */}
      <div className="gov-tiles">
        <div className="gov-tile">
          <span className="gov-tile-label">Authentification</span>
          <span className="gov-tile-value">{config.auth_mode}</span>
        </div>
        <div className="gov-tile">
          <span className="gov-tile-label">Validation des idées</span>
          <span className="gov-tile-value">
            <Badge tone={config.manager_validation_required ? "ok" : "neutral"}>
              {config.manager_validation_required ? "Par le manager" : "Directe"}
            </Badge>
          </span>
        </div>
        <div className="gov-tile">
          <span className="gov-tile-label">Conservation nominative</span>
          <span className="gov-tile-value">{config.solicitation_nominative_ttl_days} jours</span>
        </div>
        <div className="gov-tile">
          <span className="gov-tile-label">Cooldown Focus</span>
          <span className="gov-tile-value">
            {config.focus_cooldown_days > 0 ? `${config.focus_cooldown_days} jours` : "Aucun"}
          </span>
        </div>
        <div className="gov-tile">
          <span className="gov-tile-label">Classements individuels</span>
          <span className="gov-tile-value">
            <Badge tone={exposeIndividualRankings ? "warn" : "ok"}>
              {exposeIndividualRankings ? "Activé" : "Désactivé"}
            </Badge>
          </span>
        </div>
      </div>

      {/* Détails de gouvernance repliables pour alléger la page */}
      <details>
        <summary>Droits d&apos;urgence, mode Focus et pondérations de recherche</summary>
        <div className="stack mt-3">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Rôle</th>
                  {urgencyLevels.map((u) => (
                    <th key={u} className="text-center">
                      {URGENCY_LABELS[u]}
                    </th>
                  ))}
                  <th className="text-center">Écart max</th>
                  <th>Mode Focus max</th>
                </tr>
              </thead>
              <tbody>
                {ROLE_ORDER.map((role) => {
                  const rule = roleRules[role];
                  const days = focusCaps[role] ?? 0;
                  return (
                    <tr key={role}>
                      <td>{ROLE_LABELS[role]}</td>
                      {urgencyLevels.map((u) => {
                        const allowed = rule.allowedLevels.includes(u);
                        return (
                          <td key={u} className="text-center">
                            {allowed ? (
                              <span className="matrix-ok" aria-label="Autorisé">
                                ✓
                              </span>
                            ) : (
                              <span className="matrix-deny" aria-label="Refusé">
                                ✕
                              </span>
                            )}
                          </td>
                        );
                      })}
                      <td className="mono text-center">
                        {rule.maxTargetHierarchyDelta !== null
                          ? `+${rule.maxTargetHierarchyDelta}`
                          : "-"}
                      </td>
                      <td>
                        <div className="progress-inline-cell">
                          <progress className="apix-progress" value={days} max={maxFocus} />
                          <span className="mono">{days} j</span>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="grid-2">
            <div className="card-muted stack-xs">
              <strong>Recherche hybride</strong>
              <div className="bar-row">
                <span className="bar-row-label">Sémantique</span>
                <progress
                  className="apix-progress"
                  value={Math.round(vectorWeight * 100)}
                  max={100}
                />
                <span className="bar-value">{formatWeightPercent(vectorWeight)}</span>
              </div>
              <div className="bar-row">
                <span className="bar-row-label">Mots-clés</span>
                <progress
                  className="apix-progress apix-progress-amber"
                  value={Math.round(lexicalWeight * 100)}
                  max={100}
                />
                <span className="bar-value">{formatWeightPercent(lexicalWeight)}</span>
              </div>
            </div>

            <div className="card-muted stack-xs">
              <strong>Sources du profil</strong>
              <div className="bar-row">
                <span className="bar-row-label">Projets</span>
                <progress
                  className="apix-progress"
                  value={Math.round(initiativesWeight * 100)}
                  max={100}
                />
                <span className="bar-value">{formatWeightPercent(initiativesWeight)}</span>
              </div>
              <div className="bar-row">
                <span className="bar-row-label">Compétences</span>
                <progress
                  className="apix-progress apix-progress-amber"
                  value={Math.round(skillsWeight * 100)}
                  max={100}
                />
                <span className="bar-value">{formatWeightPercent(skillsWeight)}</span>
              </div>
              <div className="bar-row">
                <span className="bar-row-label">Fiche de poste</span>
                <progress
                  className="apix-progress apix-progress-slate"
                  value={Math.round(jobWeight * 100)}
                  max={100}
                />
                <span className="bar-value">{formatWeightPercent(jobWeight)}</span>
              </div>
            </div>
          </div>
        </div>
      </details>

      {/* Export JSON technique replié */}
      <details>
        <summary>Paramètres techniques complets (JSON)</summary>
        <small className="mono muted">Empreinte : {activeConfig.runtime_config_hash}</small>
        <pre className="code-block mt-2">
          {JSON.stringify({ runtime: activeConfig.runtime, build: activeConfig.build }, null, 2)}
        </pre>
      </details>
    </div>
  );
}
