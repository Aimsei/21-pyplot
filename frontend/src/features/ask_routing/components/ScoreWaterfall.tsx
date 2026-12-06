import type { ScoreBreakdown, SmoothingBreakdown } from "../../../shared/types/api";

interface ScoreWaterfallProps {
  breakdown: ScoreBreakdown;
  shield: SmoothingBreakdown;
}

/**
 * Barre empilée horizontale (waterfall) montrant la décomposition du score :
 * Projets (Bleu Nuit) + Compétences (Ambre) + Fiche de poste (Ardoise) + Rerouting (Vert/Rouge).
 */
export function ScoreWaterfall({ breakdown, shield }: ScoreWaterfallProps) {
  const segments = [
    { label: "Projets", value: breakdown.weighted_initiatives, className: "wf-initiatives" },
    { label: "Compétences", value: breakdown.weighted_skills, className: "wf-skills" },
    { label: "Fiche de poste", value: breakdown.weighted_job_description, className: "wf-job" },
  ];

  const reroutingValue = breakdown.rerouting_bonus;
  const total = Math.max(
    0.0001,
    segments.reduce((acc, s) => acc + Math.max(0, s.value), 0) + Math.abs(reroutingValue),
  );

  const compression = shield.combined_multiplier;

  return (
    <div>
      <div
        className="score-waterfall"
        role="img"
        aria-label={`Décomposition du score : projets ${breakdown.weighted_initiatives.toFixed(3)}, compétences ${breakdown.weighted_skills.toFixed(3)}, fiche de poste ${breakdown.weighted_job_description.toFixed(3)}, rerouting ${reroutingValue >= 0 ? "+" : ""}${reroutingValue.toFixed(3)}`}
      >
        {segments.map((seg) => (
          <div
            key={seg.label}
            className={`score-waterfall-segment ${seg.className}`}
            style={{ width: `${(Math.max(0, seg.value) / total) * 100}%` }}
            title={`${seg.label} : ${seg.value.toFixed(3)}`}
          />
        ))}
        {reroutingValue !== 0 ? (
          <div
            className={`score-waterfall-segment ${reroutingValue >= 0 ? "wf-rerouting-pos" : "wf-rerouting-neg"}`}
            style={{ width: `${(Math.abs(reroutingValue) / total) * 100}%` }}
            title={`Rerouting : ${reroutingValue >= 0 ? "+" : ""}${reroutingValue.toFixed(3)}`}
          />
        ) : null}
      </div>
      <div className="waterfall-legend">
        <span className="waterfall-legend-item">
          <span className="waterfall-swatch wf-initiatives" /> Projets
        </span>
        <span className="waterfall-legend-item">
          <span className="waterfall-swatch wf-skills" /> Compétences
        </span>
        <span className="waterfall-legend-item">
          <span className="waterfall-swatch wf-job" /> Poste
        </span>
        <span className="waterfall-legend-item">
          <span className={`waterfall-swatch ${reroutingValue >= 0 ? "wf-rerouting-pos" : "wf-rerouting-neg"}`} />
          Rerouting {reroutingValue >= 0 ? "+" : ""}
          {reroutingValue.toFixed(3)}
        </span>
        {shield.is_heavily_solicited ? (
          <span className="waterfall-legend-item">
            × {compression.toFixed(2)} (bouclier charge {shield.load_7d}/{shield.weekly_quota_max})
          </span>
        ) : null}
      </div>
    </div>
  );
}
