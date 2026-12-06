import { useMemo, useState } from "react";
import { Badge } from "../../../shared/components/Badge";

interface DepartmentFlow {
  period_week: string;
  source_department_name: string;
  target_department_name: string;
  skill_name: string | null;
  solicitation_count: number;
  resolved_count: number;
  rerouted_count: number;
}

interface HiveFlowGraphProps {
  flows: DepartmentFlow[];
}

const DEPARTMENTS = [
  "Cybersécurité",
  "Systèmes Embarqués",
  "Data & IA",
  "Infrastructure",
  "Qualité & Juridique",
  "Direction",
];

const SKILL_FILTERS = ["Toutes", "PKI", "HSM", "SBOM", "DO-178C", "ITAR", "ARINC-429"];

const DEPT_COLORS: Record<string, string> = {
  "Cybersécurité": "#1A2E4C",
  "Systèmes Embarqués": "#D48E15",
  "Data & IA": "#2f9e44",
  "Infrastructure": "#64748B",
  "Qualité & Juridique": "#7048e8",
  "Direction": "#c2255c",
};

/** Retourne les coordonnées (x, y) du centre d'un hexagone dans une grille axiale. */
function hexCenter(col: number, row: number, size: number): { x: number; y: number } {
  const x = size * Math.sqrt(3) * (col + row / 2);
  const y = size * 1.5 * row;
  return { x, y };
}

/** Génère les points d'un polygone hexagonal. */
function hexPoints(cx: number, cy: number, size: number): string {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const angle = (Math.PI / 180) * (60 * i - 30);
    pts.push(`${cx + size * Math.cos(angle)},${cy + size * Math.sin(angle)}`);
  }
  return pts.join(" ");
}

/**
 * Carte SVG pure disposant les 6 départements en alvéoles hexagonales
 * avec arcs orientés reflétant les flux inter-départements.
 */
export function HiveFlowGraph({ flows }: HiveFlowGraphProps) {
  const [skillFilter, setSkillFilter] = useState("Toutes");
  const [busFactorView, setBusFactorView] = useState(false);

  const size = 42;
  const positions = useMemo(() => {
    const map = new Map<string, { x: number; y: number }>();
    // Disposition en 2 rangées de 3
    const layout: [number, number][] = [
      [0, 0], [1, 0], [2, 0],
      [0, 1], [1, 1], [2, 1],
    ];
    DEPARTMENTS.forEach((dept, i) => {
      const [col, row] = layout[i] ?? [i, 0];
      map.set(dept, hexCenter(col, row, size));
    });
    return map;
  }, []);

  const filteredFlows = useMemo(() => {
    if (skillFilter === "Toutes") return flows;
    return flows.filter((f) => f.skill_name === skillFilter);
  }, [flows, skillFilter]);

  // Agrège les flux par paire (source, target)
  const aggregated = useMemo(() => {
    const map = new Map<string, { source: string; target: string; count: number; resolved: number; rerouted: number }>();
    for (const f of filteredFlows) {
      const key = `${f.source_department_name}→${f.target_department_name}`;
      const existing = map.get(key);
      if (existing) {
        existing.count += f.solicitation_count;
        existing.resolved += f.resolved_count;
        existing.rerouted += f.rerouted_count;
      } else {
        map.set(key, {
          source: f.source_department_name,
          target: f.target_department_name,
          count: f.solicitation_count,
          resolved: f.resolved_count,
          rerouted: f.rerouted_count,
        });
      }
    }
    return Array.from(map.values());
  }, [filteredFlows]);

  // Détecte les silos : départements sans flux entrant/sortant
  const connectedDepts = useMemo(() => {
    const set = new Set<string>();
    for (const f of aggregated) {
      set.add(f.source);
      set.add(f.target);
    }
    return set;
  }, [aggregated]);

  const maxCount = Math.max(1, ...aggregated.map((f) => f.count));

  const svgWidth = size * Math.sqrt(3) * 3.5 + size;
  const svgHeight = size * 3 + size;

  return (
    <div className="stack">
      <div className="row-between">
        <div className="row">
          <strong>Filtre compétence :</strong>
          {SKILL_FILTERS.map((sk) => (
            <button
              key={sk}
              type="button"
              className={skillFilter === sk ? "primary" : undefined}
              style={{ fontSize: "0.8rem", padding: "0.2rem 0.5rem" }}
              onClick={() => setSkillFilter(sk)}
            >
              {sk}
            </button>
          ))}
        </div>
        <label className="inline-check">
          <input
            type="checkbox"
            checked={busFactorView}
            onChange={(e) => setBusFactorView(e.target.checked)}
          />
          <span>Vue Bus Factor</span>
        </label>
      </div>

      <div className="hive-container">
        <svg
          viewBox={`0 0 ${svgWidth} ${svgHeight}`}
          width="100%"
          style={{ maxWidth: "640px", display: "block", margin: "0 auto" }}
          role="img"
          aria-label="Graphe hexagonal des flux inter-départements"
        >
          {/* Liens (arcs) entre hexagones */}
          {aggregated.map((f, idx) => {
            const src = positions.get(f.source);
            const tgt = positions.get(f.target);
            if (!src || !tgt) return null;
            const strokeWidth = 1 + (f.count / maxCount) * 5;
            const resolutionRate = f.count > 0 ? f.resolved / f.count : 0;
            // Teinte : vert (bonne résolution) → ambre (moyenne) → rouge (faible)
            const color =
              resolutionRate >= 0.66 ? "#2f9e44" : resolutionRate >= 0.33 ? "#D48E15" : "#e03131";
            const opacity = 0.3 + (f.count / maxCount) * 0.6;

            // Ligne avec flèche
            const midX = (src.x + tgt.x) / 2;
            const midY = (src.y + tgt.y) / 2 - 10;
            return (
              <g key={`${f.source}-${f.target}-${idx}`}>
                <path
                  d={`M ${src.x} ${src.y} Q ${midX} ${midY} ${tgt.x} ${tgt.y}`}
                  fill="none"
                  stroke={color}
                  strokeWidth={strokeWidth}
                  strokeOpacity={opacity}
                  markerEnd="url(#hive-arrow)"
                />
                <title>{`${f.source} → ${f.target} : ${f.count} sollicitations · ${f.resolved} résolues · ${f.rerouted} redirigées`}</title>
              </g>
            );
          })}

          {/* Définition de la flèche */}
          <defs>
            <marker
              id="hive-arrow"
              markerWidth="8"
              markerHeight="8"
              refX="6"
              refY="3"
              orient="auto"
            >
              <path d="M0,0 L6,3 L0,6 Z" fill="#868e96" />
            </marker>
          </defs>

          {/* Hexagones des départements */}
          {DEPARTMENTS.map((dept) => {
            const pos = positions.get(dept);
            if (!pos) return null;
            const isSilo = !connectedDepts.has(dept);
            const color = DEPT_COLORS[dept] ?? "#868e96";
            const pts = hexPoints(pos.x, pos.y, size - 2);
            return (
              <g key={dept} className={`hive-hex ${isSilo ? "hive-hex-silo" : ""}`}>
                <polygon
                  points={pts}
                  fill={color}
                  fillOpacity={isSilo ? 0.15 : 0.85}
                  stroke={isSilo ? "#adb5bd" : color}
                  strokeWidth={isSilo ? 1.5 : 2}
                  className={busFactorView ? "hive-bus-factor-pulse" : undefined}
                />
                <text
                  x={pos.x}
                  y={pos.y - 4}
                  textAnchor="middle"
                  fontSize="9"
                  fill={isSilo ? "#868e96" : "#fff"}
                  fontWeight="600"
                >
                  {dept}
                </text>
                {isSilo ? (
                  <text
                    x={pos.x}
                    y={pos.y + 10}
                    textAnchor="middle"
                    fontSize="8"
                    fill="#adb5bd"
                  >
                    silo
                  </text>
                ) : null}
                {busFactorView ? (
                  <text
                    x={pos.x}
                    y={pos.y + 10}
                    textAnchor="middle"
                    fontSize="7"
                    fill="#fff"
                  >
                    BF=1
                  </text>
                ) : null}
                <title>{dept}{isSilo ? " — aucune connexion sur ce filtre" : ""}</title>
              </g>
            );
          })}
        </svg>
      </div>

      <div className="row">
        <small className="muted">
          Épaisseur = volume de sollicitations · Teinte = taux de résolution (vert ≥ 66 %, ambre ≥ 33
          %, rouge &lt; 33 %)
        </small>
        {busFactorView ? (
          <Badge tone="warn">1 compétence critique à risque (Bus Factor = 1) — aucun nom exposé</Badge>
        ) : null}
      </div>
    </div>
  );
}
