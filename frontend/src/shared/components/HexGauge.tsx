interface HexGaugeProps {
  /** Score entre 0 et 1. */
  score: number;
  /** Libellé qualitatif affiché à côté. */
  label: string;
}

function labelForScore(score: number): string {
  if (score >= 0.85) return "Très pertinent";
  if (score >= 0.7) return "Pertinent";
  if (score >= 0.5) return "Moyennement pertinent";
  if (score >= 0.3) return "Peu pertinent";
  return "Faiblement pertinent";
}

/**
 * Jauge qualitative à 5 mini-hexagones remplaçant l'affichage d'un pourcentage brut.
 * Le score exact reste accessible en title (boîte blanche).
 */
export function HexGauge({ score, label }: HexGaugeProps) {
  const filled = Math.round(score * 5);
  const qualitativeLabel = label || labelForScore(score);

  return (
    <span
      className="hex-gauge"
      role="img"
      aria-label={`Score ${score.toFixed(3)} — ${qualitativeLabel}`}
      title={`Score exact : ${score.toFixed(3)}`}
      style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
    >
      <span style={{ fontSize: "0.82rem", fontWeight: 500 }}>{qualitativeLabel}</span>
      {Array.from({ length: 5 }, (_, i) => (
        <span
          key={i}
          className={`hex-gauge-cell ${i < filled ? "hex-gauge-cell-filled" : ""}`}
          aria-hidden="true"
        />
      ))}
    </span>
  );
}
