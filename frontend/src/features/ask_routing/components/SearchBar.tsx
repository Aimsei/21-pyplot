import { useEffect, useRef, useState } from "react";
import { ApixLogo } from "../../../shared/components/ApixLogo";
import { Icon } from "../../../shared/components/Icon";
import { urgencyLabel } from "../../../shared/services/formatters";
import type {
  Department,
  JobDescription,
  QuestionVisibility,
  SecurityGroup,
  UrgencyLevel,
} from "../../../shared/types/api";

interface SearchBarProps {
  appTitle: string;
  compact: boolean;
  focusTick?: number;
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
  visibility: QuestionVisibility;
  onVisibilityChange: (val: QuestionVisibility) => void;
  restrictedAllowed: boolean;
  securityGroups: SecurityGroup[];
  allowedGroupIds: string[];
  onToggleAllowedGroupId: (gid: string) => void;
  isPrivateEphemeral: boolean;
  onIsPrivateEphemeralChange: (val: boolean) => void;
  departments: Department[];
  jobDescriptions: JobDescription[];
  loading: boolean;
  onSubmit: (overrideQuery?: string) => void;
}

const SAMPLE_PROMPTS: { label: string; prompt: string }[] = [
  {
    label: "Certificat mTLS / PKI",
    prompt: "Comment renouveler un certificat mTLS interne signé par la PKI sur Kubernetes ?",
  },
  {
    label: "Crypto post-quantique",
    prompt: "Cryptographie post-quantique ML-KEM en Python",
  },
  {
    label: "Banc HIL ARINC 429",
    prompt: "Banc de test HIL pour trames ARINC 429 en DO-178C",
  },
  {
    label: "Test ACL HELIOS",
    prompt: "Programme HELIOS ORION-X7 VALKYRIE-88",
  },
];

/**
 * Barre de prompt épurée orientée humain (règle des 3 secondes) :
 * - État initial centré avec trame nid d'abeille ultra-subtile (3,5 %)
 * - Filtres compacts intégrés en puces, options avancées repliées par défaut
 * - Soumission rapide `Ctrl+Enter` / `Cmd+Enter`, focus global `Ctrl+K`
 */
export function SearchBar({
  appTitle,
  compact,
  focusTick = 0,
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
  visibility,
  onVisibilityChange,
  restrictedAllowed,
  securityGroups,
  allowedGroupIds,
  onToggleAllowedGroupId,
  isPrivateEphemeral,
  onIsPrivateEphemeralChange,
  departments,
  jobDescriptions,
  loading,
  onSubmit,
}: SearchBarProps) {
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const [showAdvanced, setShowAdvanced] = useState(false);

  useEffect(() => {
    if (focusTick > 0) {
      textareaRef.current?.focus();
    }
  }, [focusTick]);

  const activeAdvancedCount =
    (visibility === "restricted" ? 1 : 0) +
    (isPrivateEphemeral ? 1 : 0) +
    (!includeExpired ? 1 : 0);

  return (
    <section
      className={compact ? "ask-hero-compact stack-sm" : "ask-hero-wrap honeycomb-bg"}
      aria-label="Recherche de pairs et questions passées"
    >
      {!compact ? (
        <div>
          <h1 className="ask-hero-title">
            <ApixLogo size={34} showWordmark={false} />
            <span>Qui peut vous aider aujourd&apos;hui ?</span>
          </h1>
          <p className="ask-hero-lead">
            Décrivez votre blocage : <strong>{appTitle}</strong> vous relie aux bons collègues
            <br />
            <small className="muted">
              100 % interne · sans IA générative · selon vos droits d&apos;habilitation
            </small>
          </p>
        </div>
      ) : null}

      <form
        className="prompt-box"
        onSubmit={(e) => {
          e.preventDefault();
          onSubmit();
        }}
      >
        <label htmlFor="ask-prompt-input" className="sr-only">
          Décrivez votre problème ou votre question (vers un humain interne)
        </label>
        <textarea
          ref={textareaRef}
          id="ask-prompt-input"
          className="prompt-textarea"
          rows={compact ? 2 : 3}
          placeholder="Ex : Comment renouveler un certificat mTLS interne sur Kubernetes ou générer un SBOM CycloneDX offline ?"
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
          onKeyDown={(e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
              e.preventDefault();
              onSubmit();
            }
          }}
        />

        {urgencyLevel === "critical" && requireReasonForCritical ? (
          <div className="mt-1 mb-0">
            <label className="field">
              <span>Motif d&apos;urgence critique (obligatoire à l&apos;envoi)</span>
              <input
                type="text"
                placeholder="Ex : Blocage mise en production / incident sécurité"
                value={urgencyReason}
                onChange={(e) => onUrgencyReasonChange(e.target.value)}
              />
            </label>
          </div>
        ) : null}

        <div className="prompt-toolbar">
          <div className="prompt-chips">
            <select
              aria-label="Filtrer par département"
              className={`prompt-chip-select ${departmentId ? "prompt-chip-select-active" : ""}`.trim()}
              value={departmentId}
              onChange={(e) => onDepartmentChange(e.target.value)}
            >
              <option value="">Département</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>

            <select
              aria-label="Filtrer par fiche de poste"
              className={`prompt-chip-select ${jobDescriptionId ? "prompt-chip-select-active" : ""}`.trim()}
              value={jobDescriptionId}
              onChange={(e) => onJobDescriptionChange(e.target.value)}
            >
              <option value="">Poste</option>
              {jobDescriptions.map((jd) => (
                <option key={jd.id} value={jd.id}>
                  {jd.title}
                </option>
              ))}
            </select>

            {urgencyEnabled ? (
              <select
                aria-label="Niveau d'urgence"
                className={`prompt-chip-select ${urgencyLevel !== "normal" ? "prompt-chip-select-active" : ""}`.trim()}
                value={urgencyLevel}
                onChange={(e) => onUrgencyChange(e.target.value as UrgencyLevel)}
              >
                {urgencyLevels.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    Urgence : {urgencyLabel(lvl)}
                  </option>
                ))}
              </select>
            ) : null}

            <button
              type="button"
              className="prompt-chip-toggle"
              aria-pressed={isTemporary}
              onClick={() => onIsTemporaryChange(!isTemporary)}
              title={`Marquer comme question temporaire (expiration ${defaultTempDays} j)`}
            >
              <Icon name="clock" size={13} />
              <span>Temporaire ({defaultTempDays} j)</span>
            </button>

            <button
              type="button"
              className="prompt-chip-toggle"
              aria-expanded={showAdvanced || visibility === "restricted"}
              aria-pressed={activeAdvancedCount > 0}
              onClick={() => setShowAdvanced((v) => !v)}
            >
              <Icon name="filter" size={13} />
              <span>
                Confidentialité{activeAdvancedCount > 0 ? ` (${activeAdvancedCount})` : ""}
              </span>
            </button>
          </div>

          <button type="submit" className="primary" disabled={loading}>
            <Icon name="search" size={15} />
            <span>{loading ? "Recherche locale…" : "Trouver un pair"}</span>
            {!loading ? <span className="kbd">Ctrl ↵</span> : null}
          </button>
        </div>

        {showAdvanced || visibility === "restricted" ? (
          <div className="prompt-advanced-panel">
            {restrictedAllowed ? (
              <div className="grid-2">
                <label className="field">
                  <span>Confidentialité de la question enregistrée</span>
                  <select
                    value={visibility}
                    onChange={(e) => onVisibilityChange(e.target.value as QuestionVisibility)}
                  >
                    <option value="public">Publique (aide les collègues)</option>
                    <option value="restricted" disabled={securityGroups.length === 0}>
                      Restreinte à mes groupes habilités
                    </option>
                  </select>
                </label>
              </div>
            ) : null}

            {restrictedAllowed && visibility === "restricted" ? (
              <div className="stack-xs">
                <small>
                  <strong>Groupes autorisés (obligatoire)</strong> — seuls les collègues membres
                  d&apos;au moins un de ces groupes pourront voir ou recevoir la question :
                </small>
                <div className="row-md">
                  {securityGroups.map((g) => (
                    <label key={g.id} className="inline-check">
                      <input
                        type="checkbox"
                        checked={allowedGroupIds.includes(g.id)}
                        onChange={() => onToggleAllowedGroupId(g.id)}
                      />
                      <span className="mono">{g.code}</span>
                    </label>
                  ))}
                </div>
              </div>
            ) : null}

            <div className="row-md">
              <label className="inline-check">
                <input
                  type="checkbox"
                  checked={isPrivateEphemeral}
                  onChange={(e) => onIsPrivateEphemeralChange(e.target.checked)}
                />
                <span>Éphémère privée (non indexée dans les questions similaires)</span>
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
          </div>
        ) : null}
      </form>

      <div
        className={`prompt-suggestions ${compact ? "prompt-suggestions-inline" : ""}`.trim()}
        aria-label="Suggestions de requêtes"
      >
        <small className="muted">Suggestions :</small>
        {SAMPLE_PROMPTS.map((sample) => (
          <button
            key={sample.label}
            type="button"
            className="prompt-suggestion-pill"
            onClick={() => {
              onQueryChange(sample.prompt);
              onSubmit(sample.prompt);
            }}
          >
            {sample.label}
          </button>
        ))}
      </div>
    </section>
  );
}
