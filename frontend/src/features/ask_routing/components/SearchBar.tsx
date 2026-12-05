import { urgencyLabel } from "../../../shared/services/formatters";
import type { Department, JobDescription, UrgencyLevel } from "../../../shared/types/api";

interface SearchBarProps {
  query: string;
  onQueryChange: (val: string) => void;
  departmentId: string;
  onDepartmentChange: (val: string) => void;
  jobDescriptionId: string;
  onJobDescriptionChange: (val: string) => void;
  urgencyLevel: UrgencyLevel;
  onUrgencyChange: (val: UrgencyLevel) => void;
  urgencyLevels: UrgencyLevel[];
  urgencyEnabled: boolean;
  requireReasonForCritical: boolean;
  urgencyReason: string;
  onUrgencyReasonChange: (val: string) => void;
  isTemporary: boolean;
  onIsTemporaryChange: (val: boolean) => void;
  defaultTempDays: number;
  includeExpired: boolean;
  onIncludeExpiredChange: (val: boolean) => void;
  departments: Department[];
  jobDescriptions: JobDescription[];
  loading: boolean;
  onSubmit: () => void;
}

const SAMPLE_PROMPTS = [
  "Comment renouveler un certificat mTLS interne signé par la PKI sur Kubernetes ?",
  "Cryptographie post-quantique ML-KEM en Python",
  "Banc de test HIL pour trames ARINC 429 en DO-178C",
  "Programme HELIOS ORION-X7 VALKYRIE-88",
];

export function SearchBar({
  query,
  onQueryChange,
  departmentId,
  onDepartmentChange,
  jobDescriptionId,
  onJobDescriptionChange,
  urgencyLevel,
  onUrgencyChange,
  urgencyLevels,
  urgencyEnabled,
  requireReasonForCritical,
  urgencyReason,
  onUrgencyReasonChange,
  isTemporary,
  onIsTemporaryChange,
  defaultTempDays,
  includeExpired,
  onIncludeExpiredChange,
  departments,
  jobDescriptions,
  loading,
  onSubmit,
}: SearchBarProps) {
  return (
    <form
      className="card stack"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit();
      }}
    >
      <label className="field">
        <span>Décrivez votre problème ou votre question (vers un humain interne)</span>
        <textarea
          rows={3}
          placeholder="Ex : Qui peut m'aider à configurer un certificat mTLS interne ou générer un SBOM CycloneDX offline ?"
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
        />
      </label>

      <div className="grid-2">
        <label className="field">
          <span>Département (optionnel)</span>
          <select value={departmentId} onChange={(e) => onDepartmentChange(e.target.value)}>
            <option value="">Tous les départements</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Fiche de poste (optionnel)</span>
          <select
            value={jobDescriptionId}
            onChange={(e) => onJobDescriptionChange(e.target.value)}
          >
            <option value="">Tous les postes</option>
            {jobDescriptions.map((jd) => (
              <option key={jd.id} value={jd.id}>
                {jd.title}
              </option>
            ))}
          </select>
        </label>

        {urgencyEnabled ? (
          <label className="field">
            <span>Niveau d&apos;urgence</span>
            <select
              value={urgencyLevel}
              onChange={(e) => onUrgencyChange(e.target.value as UrgencyLevel)}
            >
              {urgencyLevels.map((lvl) => (
                <option key={lvl} value={lvl}>
                  {urgencyLabel(lvl)}
                </option>
              ))}
            </select>
          </label>
        ) : null}

        {urgencyLevel === "critical" && requireReasonForCritical ? (
          <label className="field">
            <span>Justification urgence critique (obligatoire à l&apos;envoi)</span>
            <input
              type="text"
              placeholder="Ex : Blocage mise en production / incident sécurité"
              value={urgencyReason}
              onChange={(e) => onUrgencyReasonChange(e.target.value)}
            />
          </label>
        ) : null}
      </div>

      <div className="row-between">
        <div className="row">
          <label className="inline-check">
            <input
              type="checkbox"
              checked={isTemporary}
              onChange={(e) => onIsTemporaryChange(e.target.checked)}
            />
            <span>Question temporaire (expiration {defaultTempDays} j)</span>
          </label>
          <label className="inline-check">
            <input
              type="checkbox"
              checked={includeExpired}
              onChange={(e) => onIncludeExpiredChange(e.target.checked)}
            />
            <span>Inclure les questions expirées</span>
          </label>
        </div>

        <button type="submit" className="primary" disabled={loading}>
          {loading ? "Recherche locale en cours…" : "Trouver les bonnes personnes"}
        </button>
      </div>

      <div className="row">
        <small className="muted">Exemples rapides :</small>
        {SAMPLE_PROMPTS.map((sample) => (
          <button
            key={sample}
            type="button"
            onClick={() => onQueryChange(sample)}
            style={{ fontSize: "0.78rem", padding: "0.2rem 0.5rem" }}
          >
            {sample.length > 42 ? `${sample.slice(0, 42)}…` : sample}
          </button>
        ))}
      </div>
    </form>
  );
}
