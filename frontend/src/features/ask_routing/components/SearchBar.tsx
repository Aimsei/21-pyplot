import { useState } from "react";
import { ApixLogo } from "../../../shared/components/ApixLogo";
import { Icon } from "../../../shared/components/Icon";
import { urgencyLabel } from "../../../shared/services/formatters";
import type {
  Department,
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
  loading: boolean;
  onSubmit: (overrideQuery?: string) => void;
}

const SAMPLE_PROMPTS: { label: string; prompt: string }[] = [
  {
    label: "Certificat de sécurité",
    prompt: "Comment renouveler un certificat de sécurité sur nos serveurs ?",
  },
  {
    label: "Conservation données & RGPD",
    prompt: "Quelle est la durée de conservation des logs et données personnelles (RGPD / CSE) ?",
  },
  {
    label: "Déploiement Docker",
    prompt: "Comment déployer une application avec Docker et Kubernetes ?",
  },
  {
    label: "Recherche PostgreSQL",
    prompt:
      "Comment optimiser une base de données PostgreSQL pour rechercher dans 500 000 documents ?",
  },
];

/**
 * Barre de recherche aérée orientée humain :
 * - Espace généreux pour inviter à poser sa question
 * - Uniquement « Tous les services » + « Plus d'options » (qui regroupe priorité et confidentialité)
 * - 4 exemples concrets vérifiés retournant questions proches et collègues pertinents
 */
export function SearchBar({
  appTitle,
  compact,
  query,
  onQueryChange,
  departmentId,
  onDepartmentChange,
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
  loading,
  onSubmit,
}: SearchBarProps) {
  const [showOptions, setShowOptions] = useState(false);

  const activeOptionsCount =
    (urgencyLevel !== "normal" ? 1 : 0) +
    (isTemporary ? 1 : 0) +
    (visibility === "restricted" ? 1 : 0) +
    (isPrivateEphemeral ? 1 : 0) +
    (!includeExpired ? 1 : 0);

  return (
    <section
      className={compact ? "ask-hero-compact stack" : "ask-hero-wrap honeycomb-bg"}
      aria-label="Recherche de collègues et de questions passées"
    >
      {!compact ? (
        <div className="ask-hero-heading">
          <h1 className="ask-hero-title">
            <ApixLogo size={40} showWordmark={false} />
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
          placeholder="Ex : Bonjour, je cherche quelqu'un qui sait comment renouveler un certificat, ou qui connaît la durée de conservation des logs…"
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
        />

        {urgencyLevel === "critical" && requireReasonForCritical ? (
          <div className="mt-2 mb-0">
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

            <button
              type="button"
              className="prompt-chip-toggle"
              aria-expanded={showOptions || visibility === "restricted" || urgencyLevel !== "normal"}
              aria-pressed={activeOptionsCount > 0}
              onClick={() => setShowOptions((v) => !v)}
            >
              <Icon name="filter" size={14} />
              <span>
                Plus d&apos;options{activeOptionsCount > 0 ? ` (${activeOptionsCount})` : ""}
              </span>
            </button>
          </div>

          <button type="submit" className="btn-search-primary" disabled={loading}>
            <Icon name="search" size={16} />
            <span>{loading ? "Recherche…" : "Rechercher"}</span>
            {!loading ? <Icon name="arrow-right" size={15} /> : null}
          </button>
        </div>

        {showOptions || visibility === "restricted" || urgencyLevel !== "normal" ? (
          <div className="prompt-advanced-panel">
            <div className="grid-2">
              {urgencyEnabled ? (
                <label className="field">
                  <span>Priorité de la demande</span>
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

              {restrictedAllowed ? (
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
              ) : null}
            </div>

            {restrictedAllowed && visibility === "restricted" ? (
              <div className="stack-xs">
                <small>
                  <strong>Groupes autorisés (obligatoire) :</strong>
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
        <small className="muted">Essayer un exemple :</small>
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
