import { useOnlineStatus } from "../hooks/useOnlineStatus";

interface AirGappedBadgeProps {
  /** Durée de la dernière recherche en ms (optionnel). */
  lastSearchMs?: number | null;
  /** Nombre de profils analysés (optionnel). */
  candidatesEvaluated?: number | null;
  /** Nombre de questions similaires analysées (optionnel). */
  questionsAnalyzed?: number | null;
}

/**
 * Pastille sobre affichée en pied de sidebar prouvant le fonctionnement 100 % local :
 * - État réseau détecté (navigator.onLine)
 * - Latence réelle de la dernière recherche en ms
 * - Aucune donnée envoyée vers Internet
 */
export function AirGappedBadge({
  lastSearchMs,
  candidatesEvaluated,
  questionsAnalyzed,
}: AirGappedBadgeProps) {
  const online = useOnlineStatus();

  return (
    <div className="air-gapped-badge" role="status" aria-live="polite">
      {online ? (
        <span className="air-gapped-dot air-gapped-dot-online" aria-hidden="true" />
      ) : (
        <span className="air-gapped-dot air-gapped-dot-offline" aria-hidden="true" />
      )}
      <span className="air-gapped-text">
        {online ? (
          <>
            Local · ONNX 384d · 0 appel cloud
          </>
        ) : (
          <strong className="air-gapped-offline-label">
            ✈ Mode hors-ligne détecté — Apix 100 % opérationnel
          </strong>
        )}
      </span>
      {lastSearchMs != null ? (
        <small className="muted air-gapped-latency">
          {candidatesEvaluated != null ? `${candidatesEvaluated} profils` : ""}
          {candidatesEvaluated != null && questionsAnalyzed != null ? " + " : ""}
          {questionsAnalyzed != null ? `${questionsAnalyzed} questions` : ""}
          {candidatesEvaluated != null || questionsAnalyzed != null ? " analysés localement en " : ""}
          <span className="mono">{lastSearchMs} ms</span> · 0 token envoyé à Internet
        </small>
      ) : null}
    </div>
  );
}
