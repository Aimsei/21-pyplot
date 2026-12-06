import type { ScoreBreakdown, SmoothingBreakdown } from "../../../shared/types/api";

interface ScoreWaterfallProps {
  breakdown: ScoreBreakdown;
  shield: SmoothingBreakdown;
}

/**
 * Barre empilée horizontale SVG (100 % compatible CSP stricte `style-src 'self'`, zéro style inline) :
 * Projets (Bleu Nuit) + Compétences (Ambre) + Fiche de poste (Ardoise) + Rerouting (Vert/Rouge).
 */
export function ScoreWaterfall({ breakdown, shield }: ScoreWaterfallProps) {
  const reroutingValue = breakdown.rerouting_bonus;
  const rawSegments = [
    {
      label: "Projets",
      value: Math.max(0, breakdown.weighted_initiatives),
      className: "wf-initiatives",
      title: `Projets : ${breakdown.weighted_initiatives.toFixed(3)}`,
    },
    {
      label: "Compétences",
      value: Math.max(0, breakdown.weighted_skills),
      className: "wf-skills",
      title: `Compétences : ${breakdown.weighted_skills.toFixed(3)}`,
    },
    {
      label: "Fiche de poste",
      value: Math.max(0, breakdown.weighted_job_description),
      className: "wf-job",
      title: `Fiche de poste : ${breakdown.weighted_job_description.toFixed(3)}`,
    },
  ];

  if (reroutingValue !== 0) {
    rawSegments.push({
      label: "Rerouting",
      value: Math.abs(reroutingValue),
      className: reroutingValue >= 0 ? "wf-rerouting-pos" : "wf-rerouting-neg",
      title: `Rerouting : ${reroutingValue >= 0 ? "+" : ""}${reroutingValue.toFixed(3)}`,
    });
  }

  const total = Math.max(
    0.0001,
    rawSegments.reduce((acc, s) => acc + s.value, 0),
  );

  let cursor = 0;
  const positioned = rawSegments.map((seg) => {
    const width = (seg.value / total) * 100;
    const x = cursor;
    cursor += width;
    return { ...seg, x, width };
  });

  const compression = shield.combined_multiplier;

  return (
    <div>
      <svg
        className="score-waterfall-svg"
        viewBox="0 0 100 10"
        preserveAspectRatio="none"
        role="img"
        aria-label={`Décomposition du score : projets ${breakdown.weighted_initiatives.toFixed(3)}, compétences ${breakdown.weighted_skills.toFixed(3)}, fiche de poste ${breakdown.weighted_job_description.toFixed(3)}, rerouting ${reroutingValue >= 0 ? "+" : ""}${reroutingValue.toFixed(3)}`}
      >
        {positioned.map((seg) => (
          <rect
            key={seg.label}
            x={seg.x}
            y={0}
            width={seg.width}
            height={10}
            className={seg.className}
          >
            <title>{seg.title}</title>
          </rect>
        ))}
      </svg>
      <div className="waterfall-legend">
        <span className="waterfall-legend-item">
          <span className="waterfall-swatch wf-initiatives" aria-hidden="true" /> Projets
        </span>
        <span className="waterfall-legend-item">
          <span className="waterfall-swatch wf-skills" aria-hidden="true" /> Compétences
        </span>
        <span className="waterfall-legend-item">
          <span className="waterfall-swatch wf-job" aria-hidden="true" /> Poste
        </span>
        {reroutingValue !== 0 ? (
          <span className="waterfall-legend-item">
            <span
              className={`waterfall-swatch ${reroutingValue >= 0 ? "wf-rerouting-pos" : "wf-rerouting-neg"}`}
              aria-hidden="true"
            />
            Rerouting {reroutingValue >= 0 ? "+" : ""}
            {reroutingValue.toFixed(3)}
          </span>
        ) : null}
        {shield.is_heavily_solicited ? (
          <span className="waterfall-legend-item">
            Lissage ×{compression.toFixed(2)} ({shield.load_7d}/{shield.weekly_quota_max})
          </span>
        ) : null}
      </div>
    </div>
  );
}
