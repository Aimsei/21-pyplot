import { Alert } from "../../../shared/components/Alert";
import { Badge, type BadgeTone } from "../../../shared/components/Badge";
import { Icon } from "../../../shared/components/Icon";
import { formatDate, formatPercent } from "../../../shared/services/formatters";
import type { SimilarityCheckResponse } from "../../../shared/types/api";
import { HexRadarSvg } from "./HexRadarSvg";

interface SimilarityRadarProps {
  similarity: SimilarityCheckResponse | null;
  loading: boolean;
  duplicateThreshold: number;
  synergyThreshold: number;
  onInspect: (id: string) => void;
}

function getRadarStatus(
  loading: boolean,
  similarity: SimilarityCheckResponse | null,
): { label: string; tone: BadgeTone } {
  if (loading) return { label: "Analyse…", tone: "info" };
  if (!similarity) return { label: "En attente de saisie", tone: "neutral" };
  if (similarity.duplicates.length > 0) return { label: "Doublon probable", tone: "danger" };
  if (similarity.synergies.length > 0) return { label: "Synergie détectée", tone: "warn" };
  return { label: "Champ libre", tone: "ok" };
}

/** Panneau latéral sticky temps réel affichant les doublons (> 85 %) et synergies (70–85 %). */
export function SimilarityRadar({
  similarity,
  loading,
  duplicateThreshold,
  synergyThreshold,
  onInspect,
}: SimilarityRadarProps) {
  const status = getRadarStatus(loading, similarity);

  return (
    <aside
      className="card stack-sm radar-sticky"
      aria-label="Radar anti-doublons temps réel"
      aria-live="polite"
    >
      <div className="row-between">
        <h3>Radar doublons &amp; synergies</h3>
        <Badge tone={status.tone}>{status.label}</Badge>
      </div>
      <small className="muted">
        Analyse vectorielle locale (inclut les projets archivés, sous contrôle ACL strict). Doublon
        : &gt; {formatPercent(duplicateThreshold)} · Synergie : {formatPercent(synergyThreshold)}–
        {formatPercent(duplicateThreshold)}.
      </small>

      {similarity && (similarity.duplicates.length > 0 || similarity.synergies.length > 0) ? (
        <div className="stack-xs">
          <HexRadarSvg
            duplicates={similarity.duplicates}
            synergies={similarity.synergies}
            duplicateThreshold={duplicateThreshold}
            synergyThreshold={synergyThreshold}
            onInspect={onInspect}
          />
          <div className="row-center">
            <small className="muted">
              <span className="legend-dot-danger">●</span> &gt;{formatPercent(duplicateThreshold)}{" "}
              doublon · <span className="legend-dot-amber">●</span>{" "}
              {formatPercent(synergyThreshold)}–{formatPercent(duplicateThreshold)} synergie
            </small>
          </div>
        </div>
      ) : null}

      {!loading && !similarity ? (
        <p className="card-muted muted mb-0">
          Commencez à saisir un titre et un résumé pour détecter les initiatives proches.
        </p>
      ) : null}

      {similarity && similarity.duplicates.length === 0 && similarity.synergies.length === 0 ? (
        <Alert tone="ok">
          Aucun doublon ni synergie forte détecté parmi les projets qui vous sont accessibles.
        </Alert>
      ) : null}

      {similarity && similarity.duplicates.length > 0 ? (
        <div className="stack-sm">
          <strong className="text-danger">
            Doublons probables ({similarity.duplicates.length})
          </strong>
          {similarity.duplicates.map((m) => (
            <div key={m.initiative_id} className="card-muted stack-xs">
              <div className="row-between-top">
                <strong>{m.title}</strong>
                <Badge tone="danger">{formatPercent(m.similarity_score)}</Badge>
              </div>
              {m.status === "archived" ? (
                <Badge tone="danger">
                  <Icon name="alert" size={12} />
                  <span>Déjà tenté et abandonné — voir le motif</span>
                </Badge>
              ) : null}
              <small className="muted">
                {m.status_label} · {m.department_name} · Auteur : {m.created_by_name} (
                {formatDate(m.created_at)})
              </small>
              <p className="mb-0">{m.public_summary}</p>
              {m.archive_reason ? (
                <small className="text-danger">Motif d&apos;archivage : {m.archive_reason}</small>
              ) : null}
              <div>
                <button
                  type="button"
                  className="btn-sm"
                  onClick={() => onInspect(m.initiative_id)}
                >
                  Voir la fiche
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : null}

      {similarity && similarity.synergies.length > 0 ? (
        <div className="stack-sm">
          <strong className="text-warn">
            Synergies potentielles ({similarity.synergies.length})
          </strong>
          {similarity.synergies.map((m) => (
            <div key={m.initiative_id} className="card-muted stack-xs">
              <div className="row-between-top">
                <strong>{m.title}</strong>
                <Badge tone="warn">{formatPercent(m.similarity_score)}</Badge>
              </div>
              <small className="muted">
                {m.status_label} · {m.department_name} · Auteur : {m.created_by_name}
              </small>
              <p className="mb-0">{m.public_summary}</p>
              <div>
                <button
                  type="button"
                  className="btn-sm"
                  onClick={() => onInspect(m.initiative_id)}
                >
                  Voir la fiche
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </aside>
  );
}
