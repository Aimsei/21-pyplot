interface HexGaugeProps {
  /** Score entre 0 et 1. */
  score: number;
  /** Libellé qualitatif optionnel affiché à côté (calculé automatiquement si vide). */
  label: string;
  /** Optionnel : score du meilleur résultat pour qualifier la pertinence relative. */
  topScore?: number;
}

function labelForScore(score: number): string {
  if (score >= 0.85) return "Très pertinent";
  if (score >= 0.7) return "Pertinent";
  if (score >= 0.5) return "Moyennement pertinent";
  if (score >= 0.3) return "Peu pertinent";
  return "Faiblement pertinent";
}

function relativeLabelForScore(score: number, topScore: number): string {
  if (topScore <= 0) return labelForScore(score);
  const ratio = score / topScore;
  if (ratio >= 0.85) return "Très pertinent";
  if (ratio >= 0.6) return "Pertinent";
  return "Piste complémentaire";
}

/**
 * Jauge qualitative à 5 mini-hexagones remplaçant l'affichage d'un pourcentage brut anxiogène.
 * Le score exact reste accessible en `title` et `aria-label` (boîte blanche).
 */
export function HexGauge({ score, label, topScore }: HexGaugeProps) {
  const normalized =
    topScore !== undefined && topScore > 0
      ? Math.max(0.2, Math.min(1, score / topScore))
      : Math.max(0, Math.min(1, score));
  const filled = Math.max(0, Math.min(5, Math.round(normalized * 5)));
  const qualitativeLabel =
    label || (topScore !== undefined ? relativeLabelForScore(score, topScore) : labelForScore(score));

  return (
    <span
      className="hex-gauge"
      role="img"
      aria-label={`Score ${score.toFixed(3)} : ${qualitativeLabel}`}
      title={`Score exact : ${score.toFixed(3)}`}
    >
      <span className="hex-gauge-label">{qualitativeLabel}</span>
      {Array.from({ length: 5 }, (_, i) => (
        <span
          key={i}
          className={`hex-gauge-cell ${i < filled ? "hex-gauge-cell-filled" : ""}`.trim()}
          aria-hidden="true"
        />
      ))}
    </span>
  );
}
