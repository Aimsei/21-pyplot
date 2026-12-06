import { Badge } from "../../../shared/components/Badge";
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

/** Panneau latéral temps réel affichant les doublons (> 0,85) et synergies (0,70–0,85). */
export function SimilarityRadar({
  similarity,
  loading,
  duplicateThreshold,
  synergyThreshold,
  onInspect,
}: SimilarityRadarProps) {
  return (
    <aside className="card stack" aria-label="Radar anti-doublons temps réel">
      <h3>Radar doublons &amp; synergies</h3>
      <small className="muted">
        Analyse vectorielle en temps réel (inclut les projets archivés, sous contrôle ACL strict).
        Doublon probable : &gt; {formatPercent(duplicateThreshold)} · Synergie :{" "}
        {formatPercent(synergyThreshold)}–{formatPercent(duplicateThreshold)}.
      </small>

      {/* Radar hexagonal visuel */}
      {similarity && (similarity.duplicates.length > 0 || similarity.synergies.length > 0) ? (
        <div className="hex-radar-container">
          <HexRadarSvg
            duplicates={similarity.duplicates}
            synergies={similarity.synergies}
            duplicateThreshold={duplicateThreshold}
            synergyThreshold={synergyThreshold}
            onInspect={onInspect}
          />
          <div className="row" style={{ justifyContent: "center", marginTop: "4px" }}>
            <small className="muted">
              <span style={{ color: "#e03131" }}>●</span> &gt;{formatPercent(duplicateThreshold)} doublon ·{" "}
              <span style={{ color: "#D48E15" }}>●</span> {formatPercent(synergyThreshold)}–{formatPercent(duplicateThreshold)} synergie
            </small>
          </div>
        </div>
      ) : null}

      {loading ? <p className="muted">Analyse en cours…</p> : null}

      {!loading && !similarity ? (
        <p className="card-muted muted">
          Commencez à saisir un titre et un résumé pour détecter les initiatives proches.
        </p>
      ) : null}

      {similarity && similarity.duplicates.length === 0 && similarity.synergies.length === 0 ? (
        <div className="alert alert-ok" style={{ marginBottom: 0 }}>
          Aucun doublon ni synergie forte détecté parmi les projets qui vous sont accessibles.
        </div>
      ) : null}

      {similarity && similarity.duplicates.length > 0 ? (
        <div className="stack">
          <strong style={{ color: "var(--color-danger-text)" }}>
            Doublons probables ({similarity.duplicates.length})
          </strong>
          {similarity.duplicates.map((m) => (
            <div key={m.initiative_id} className="card-muted stack">
              <div className="row-between">
                <strong>{m.title}</strong>
                <Badge tone="danger">{formatPercent(m.similarity_score)}</Badge>
              </div>
              <small className="muted">
                {m.status_label} · {m.department_name} · Auteur : {m.created_by_name} (
                {formatDate(m.created_at)})
              </small>
              <p style={{ marginBottom: 0 }}>{m.public_summary}</p>
              {m.archive_reason ? (
                <small style={{ color: "var(--color-danger-text)" }}>
                  Motif d&apos;archivage : {m.archive_reason}
                </small>
              ) : null}
              <button type="button" onClick={() => onInspect(m.initiative_id)}>
                Voir la fiche
              </button>
            </div>
          ))}
        </div>
      ) : null}

      {similarity && similarity.synergies.length > 0 ? (
        <div className="stack">
          <strong style={{ color: "var(--color-warn-text)" }}>
            Synergies potentielles ({similarity.synergies.length})
          </strong>
          {similarity.synergies.map((m) => (
            <div key={m.initiative_id} className="card-muted stack">
              <div className="row-between">
                <strong>{m.title}</strong>
                <Badge tone="warn">{formatPercent(m.similarity_score)}</Badge>
              </div>
              <small className="muted">
                {m.status_label} · {m.department_name} · Auteur : {m.created_by_name}
              </small>
              <p style={{ marginBottom: 0 }}>{m.public_summary}</p>
              <button type="button" onClick={() => onInspect(m.initiative_id)}>
                Voir la fiche
              </button>
            </div>
          ))}
        </div>
      ) : null}
    </aside>
  );
}
