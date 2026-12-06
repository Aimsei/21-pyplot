import { useState } from "react";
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
    label: "Certificat de sécurité",
    prompt: "Qui peut m'aider à renouveler un certificat de sécurité sur nos serveurs ?",
  },
  {
    label: "Conformité RGPD",
    prompt: "J'ai une question sur le RGPD et la protection des données personnelles",
  },
  {
    label: "Déploiement Docker",
    prompt: "Comment déployer une application avec Docker et Kubernetes ?",
  },
  {
    label: "API Python & données",
    prompt: "Besoin d'aide sur une API Python et une base de données PostgreSQL",
  },
];

/**
 * Barre de recherche simple orientée humain :
 * - Grande zone de message lisible et accueillante
 * - Filtres en français courant, options secondaires repliées
 * - Aucun raccourci clavier technique imposé
 */
export function SearchBar({
  appTitle,
  compact,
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
  const [showOptions, setShowOptions] = useState(false);

  const activeOptionsCount =
    (isTemporary ? 1 : 0) +
    (visibility === "restricted" ? 1 : 0) +
    (isPrivateEphemeral ? 1 : 0) +
    (!includeExpired ? 1 : 0);

  return (
    <section
      className={compact ? "ask-hero-compact stack-sm" : "ask-hero-wrap honeycomb-bg"}
      aria-label="Recherche de collègues et de questions passées"
    >
      {!compact ? (
        <div>
          <h1 className="ask-hero-title">
            <ApixLogo size={36} showWordmark={false} />
            <span>Qui peut vous aider aujourd&apos;hui ?</span>
          </h1>
          <p className="ask-hero-lead">
            Décrivez votre besoin : <strong>{appTitle}</strong> vous met en relation avec les bons
            collègues.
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
          Décrivez votre question ou votre besoin
        </label>
        <textarea
          id="ask-prompt-input"
          className={compact ? "prompt-textarea prompt-textarea-compact" : "prompt-textarea"}
          rows={compact ? 3 : 5}
          placeholder="Ex : Bonjour, je cherche quelqu'un qui connaît la procédure pour renouveler un certificat, ou qui peut répondre à une question RGPD…"
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
        />

        {urgencyLevel === "critical" && requireReasonForCritical ? (
          <div className="mt-1 mb-0">
            <label className="field">
              <span>Pourquoi est-ce urgent ? (obligatoire)</span>
              <input
                type="text"
                placeholder="Ex : Blocage sur une livraison client aujourd'hui"
                value={urgencyReason}
                onChange={(e) => onUrgencyReasonChange(e.target.value)}
              />
            </label>
          </div>
        ) : null}

        <div className="prompt-toolbar">
          <div className="prompt-chips">
            <select
              aria-label="Filtrer par service"
              className={`prompt-chip-select ${departmentId ? "prompt-chip-select-active" : ""}`.trim()}
              value={departmentId}
              onChange={(e) => onDepartmentChange(e.target.value)}
            >
              <option value="">Tous les services</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>

            <select
              aria-label="Filtrer par métier"
              className={`prompt-chip-select ${jobDescriptionId ? "prompt-chip-select-active" : ""}`.trim()}
              value={jobDescriptionId}
              onChange={(e) => onJobDescriptionChange(e.target.value)}
            >
              <option value="">Tous les métiers</option>
              {jobDescriptions.map((jd) => (
                <option key={jd.id} value={jd.id}>
                  {jd.title}
                </option>
              ))}
            </select>

            {urgencyEnabled ? (
              <select
                aria-label="Niveau de priorité"
                className={`prompt-chip-select ${urgencyLevel !== "normal" ? "prompt-chip-select-active" : ""}`.trim()}
                value={urgencyLevel}
                onChange={(e) => onUrgencyChange(e.target.value as UrgencyLevel)}
              >
                {urgencyLevels.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    Priorité : {urgencyLabel(lvl)}
                  </option>
                ))}
              </select>
            ) : null}

            <button
              type="button"
              className="prompt-chip-toggle"
              aria-expanded={showOptions || visibility === "restricted"}
              aria-pressed={activeOptionsCount > 0}
              onClick={() => setShowOptions((v) => !v)}
            >
              <Icon name="filter" size={13} />
              <span>
                Plus d&apos;options{activeOptionsCount > 0 ? ` (${activeOptionsCount})` : ""}
              </span>
            </button>
          </div>

          <button type="submit" className="primary" disabled={loading}>
            <Icon name="search" size={15} />
            <span>{loading ? "Recherche…" : "Rechercher"}</span>
          </button>
        </div>

        {showOptions || visibility === "restricted" ? (
          <div className="prompt-advanced-panel">
            {restrictedAllowed ? (
              <div className="grid-2">
                <label className="field">
                  <span>Qui peut voir cette question ?</span>
                  <select
                    value={visibility}
                    onChange={(e) => onVisibilityChange(e.target.value as QuestionVisibility)}
                  >
                    <option value="public">Toute l&apos;entreprise</option>
                    <option value="restricted" disabled={securityGroups.length === 0}>
                      Uniquement certains groupes
                    </option>
                  </select>
                </label>
              </div>
            ) : null}

            {restrictedAllowed && visibility === "restricted" ? (
              <div className="stack-xs">
                <small>
                  <strong>Groupes autorisés (obligatoire)</strong> :
                </small>
                <div className="row-md">
                  {securityGroups.map((g) => (
                    <label key={g.id} className="inline-check">
                      <input
                        type="checkbox"
                        checked={allowedGroupIds.includes(g.id)}
                        onChange={() => onToggleAllowedGroupId(g.id)}
                      />
                      <span>{g.name}</span>
                    </label>
                  ))}
                </div>
              </div>
            ) : null}

            <div className="row-md">
              <label className="inline-check">
                <input
                  type="checkbox"
                  checked={isTemporary}
                  onChange={(e) => onIsTemporaryChange(e.target.checked)}
                />
                <span>Question ponctuelle (archivée après {defaultTempDays} jours)</span>
              </label>
              <label className="inline-check">
                <input
                  type="checkbox"
                  checked={isPrivateEphemeral}
                  onChange={(e) => onIsPrivateEphemeralChange(e.target.checked)}
                />
                <span>Garder privée (ne pas proposer aux autres)</span>
              </label>
              <label className="inline-check">
                <input
                  type="checkbox"
                  checked={includeExpired}
                  onChange={(e) => onIncludeExpiredChange(e.target.checked)}
                />
                <span>Afficher aussi les anciennes questions expirées</span>
              </label>
            </div>
          </div>
        ) : null}
      </form>

      <div
        className={`prompt-suggestions ${compact ? "prompt-suggestions-inline" : ""}`.trim()}
        aria-label="Exemples de questions"
      >
        <small className="muted">Exemples :</small>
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
