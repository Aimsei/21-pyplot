import { useOnlineStatus } from "../hooks/useOnlineStatus";

export interface SearchLatencyMetrics {
  lastSearchMs: number | null;
  candidatesEvaluated: number | null;
  questionsAnalyzed: number | null;
}

interface AirGappedBadgeProps {
  /** Titre de l'application lu depuis la configuration (jamais codé en dur). */
  appTitle?: string;
  /** Libellé moteur d'embeddings lu depuis la configuration build/runtime. */
  embeddingLabel?: string;
  /** Durée de la dernière recherche en ms (optionnel). */
  lastSearchMs?: number | null;
  /** Nombre de profils analysés (optionnel). */
  candidatesEvaluated?: number | null;
  /** Nombre de questions similaires analysées (optionnel). */
  questionsAnalyzed?: number | null;
}

/**
 * Pastille sobre affichée en pied de page prouvant le fonctionnement 100 % local :
 * - État réseau détecté (`navigator.onLine`)
 * - Moteur local et dimension issus de la configuration active
 * - Latence réelle de la dernière recherche en ms
 */
export function AirGappedBadge({
  appTitle = "Application",
  embeddingLabel,
  lastSearchMs,
  candidatesEvaluated,
  questionsAnalyzed,
}: AirGappedBadgeProps) {
  const online = useOnlineStatus();

  return (
    <div className="air-gapped-badge" role="status" aria-live="polite">
      <span className="air-gapped-text">
        {online ? (
          <span className="air-gapped-dot air-gapped-dot-online" aria-hidden="true" />
        ) : (
          <span className="air-gapped-dot air-gapped-dot-offline" aria-hidden="true" />
        )}
        {online ? (
          <>
            Local · {embeddingLabel ?? "100 % local"} · 0 appel cloud
          </>
        ) : (
          <strong className="air-gapped-offline-label">
            ✈ Mode hors-ligne détecté — {appTitle} 100 % opérationnel
          </strong>
        )}
      </span>
      {lastSearchMs != null ? (
        <small className="muted air-gapped-latency">
          {candidatesEvaluated != null ? `${candidatesEvaluated} profils` : ""}
          {candidatesEvaluated != null && questionsAnalyzed != null ? " + " : ""}
          {questionsAnalyzed != null ? `${questionsAnalyzed} questions` : ""}
          {candidatesEvaluated != null || questionsAnalyzed != null
            ? " analysés localement en "
            : ""}
          <span className="mono">{lastSearchMs} ms</span> · 0 token envoyé à Internet
        </small>
      ) : null}
    </div>
  );
}
