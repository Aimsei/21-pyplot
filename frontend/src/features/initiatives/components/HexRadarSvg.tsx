import type { SimilarityMatch } from "../../../shared/types/api";

interface HexRadarSvgProps {
  duplicates: SimilarityMatch[];
  synergies: SimilarityMatch[];
  duplicateThreshold: number;
  synergyThreshold: number;
  onInspect: (id: string) => void;
}

const CX = 110;
const CY = 110;
const R_MAX = 95;

/** Génère les points d'un hexagone concentrique de rayon r. */
function hexRingPoints(r: number): string {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const angle = (Math.PI / 180) * (60 * i - 90);
    pts.push(`${CX + r * Math.cos(angle)},${CY + r * Math.sin(angle)}`);
  }
  return pts.join(" ");
}

/**
 * SVG concentrique à 3 anneaux hexagonaux :
 * - Cœur rouge (> 85 %) : Doublon probable
 * - Anneau ambre (70–85 %) : Synergie potentielle
 * - Bord neutre (< 70 %) : Champ libre
 */
export function HexRadarSvg({
  duplicates,
  synergies,
  duplicateThreshold,
  synergyThreshold,
  onInspect,
}: HexRadarSvgProps) {
  const allMatches: { match: SimilarityMatch; isDuplicate: boolean }[] = [
    ...duplicates.map((match) => ({ match, isDuplicate: true })),
    ...synergies.map((match) => ({ match, isDuplicate: false })),
  ];

  // Positionne chaque match à r = (1 - score) * R_MAX (borné dans [0, 1])
  const positioned = allMatches.map(({ match: m, isDuplicate }, idx) => {
    const clampedScore = Math.max(0, Math.min(1, m.similarity_score));
    const r = (1 - clampedScore) * R_MAX;
    // Angle réparti en cercle selon l'index
    const angle = (Math.PI / 180) * (60 * (idx % 6) - 90) + idx * 0.5;
    const x = CX + r * Math.cos(angle);
    const y = CY + r * Math.sin(angle);
    const isArchived = m.status === "archived";
    return { match: m, x, y, isDuplicate, isArchived };
  });

  const rDup = (1 - duplicateThreshold) * R_MAX;
  const rSyn = (1 - synergyThreshold) * R_MAX;

  return (
    <svg
      viewBox={`0 0 ${CX * 2} ${CY * 2}`}
      width="100%"
      style={{ maxWidth: "240px", display: "block", margin: "0 auto" }}
      role="img"
      aria-label="Radar hexagonal anti-doublons"
    >
      {/* Anneau extérieur (champ libre) */}
      <polygon
        points={hexRingPoints(R_MAX)}
        fill="none"
        stroke="#ced4da"
        strokeWidth="1"
        strokeDasharray="3 3"
      />
      {/* Anneau synergie */}
      <polygon
        points={hexRingPoints(rSyn)}
        fill="none"
        stroke="#D48E15"
        strokeWidth="1"
        strokeOpacity="0.5"
      />
      {/* Cœur doublon */}
      <polygon
        points={hexRingPoints(rDup)}
        fill="#fde8e8"
        fillOpacity="0.6"
        stroke="#e03131"
        strokeWidth="1"
      />

      {/* Labels des zones */}
      <text x={CX} y={CY - rDup - 4} textAnchor="middle" fontSize="8" fill="#8b1e1e" fontWeight="600">
        &gt;{Math.round(duplicateThreshold * 100)}%
      </text>
      <text x={CX} y={CY - rSyn - 4} textAnchor="middle" fontSize="7" fill="#7a4f01">
        {Math.round(synergyThreshold * 100)}–{Math.round(duplicateThreshold * 100)}%
      </text>

      {/* Points des matchs */}
      {positioned.map((p) => (
        <g key={p.match.initiative_id}>
          <circle
            cx={p.x}
            cy={p.y}
            r={p.isDuplicate ? 6 : 5}
            fill={p.isDuplicate ? "#e03131" : "#D48E15"}
            fillOpacity={p.isArchived ? 0.4 : 0.85}
            stroke={p.isArchived ? "#868e96" : "#fff"}
            strokeWidth="1"
            style={{ cursor: "pointer" }}
            onClick={() => onInspect(p.match.initiative_id)}
          >
            <title>{`${p.match.title} — ${Math.round(p.match.similarity_score * 100)}% · ${p.match.status_label}${p.isArchived ? " (archivé)" : ""}`}</title>
          </circle>
          {p.isArchived ? (
            <text x={p.x} y={p.y - 9} textAnchor="middle" fontSize="7" fill="#868e96">
              ✕
            </text>
          ) : null}
        </g>
      ))}

      {/* Centre */}
      <circle cx={CX} cy={CY} r="3" fill="#1A2E4C" />
      <text x={CX} y={CY + 14} textAnchor="middle" fontSize="7" fill="#495057">
        Votre brouillon
      </text>
    </svg>
  );
}
