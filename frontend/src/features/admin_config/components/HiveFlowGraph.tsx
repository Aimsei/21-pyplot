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
  /** Liste complète des départements de l'organisation (permet d'afficher les silos réels). */
  departmentNames?: string[];
}

const PALETTE = ["#1A2E4C", "#D48E15", "#2f9e44", "#475569", "#7048e8", "#c2255c", "#0b7285"];

function colorForDepartment(name: string, index: number): string {
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = (hash * 31 + name.charCodeAt(i)) >>> 0;
  }
  return PALETTE[(hash + index) % PALETTE.length] ?? "#475569";
}

/** Retourne les coordonnées (x, y) du centre d'un hexagone dans une grille axiale espacée. */
function hexCenter(col: number, row: number, spacing: number): { x: number; y: number } {
  const x = spacing * Math.sqrt(3) * (col + (row % 2) * 0.5);
  const y = spacing * 1.55 * row;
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

/** Découpe un nom de département en 1 ou 2 lignes lisibles dans une alvéole SVG. */
function splitLabel(label: string, maxChars = 15): string[] {
  const trimmed = label.trim();
  if (trimmed.length <= maxChars) return [trimmed];
  const words = trimmed.split(/\s+/);
  let line1 = "";
  let idx = 0;
  while (idx < words.length) {
    const candidate = line1 ? `${line1} ${words[idx]}` : (words[idx] ?? "");
    if (candidate.length <= maxChars || !line1) {
      line1 = candidate;
      idx += 1;
    } else {
      break;
    }
  }
  const rest = words.slice(idx).join(" ");
  if (!rest) return [line1.slice(0, maxChars - 1) + "…"];
  const line2 = rest.length > maxChars ? `${rest.slice(0, maxChars - 1)}…` : rest;
  return [line1, line2];
}

/**
 * Carte SVG pure disposant dynamiquement les départements en alvéoles hexagonales
 * avec arcs orientés reflétant les flux inter-départements anonymisés (aucun nom hardcodé).
 */
export function HiveFlowGraph({ flows, departmentNames = [] }: HiveFlowGraphProps) {
  const [skillFilter, setSkillFilter] = useState("Toutes");
  const [concentrationView, setConcentrationView] = useState(false);

  const departments = useMemo(() => {
    const set = new Set<string>(departmentNames);
    for (const f of flows) {
      set.add(f.source_department_name);
      set.add(f.target_department_name);
    }
    return Array.from(set).sort((a, b) => a.localeCompare(b, "fr"));
  }, [departmentNames, flows]);

  const skillFilters = useMemo(() => {
    const set = new Set<string>();
    for (const f of flows) {
      if (f.skill_name) set.add(f.skill_name);
    }
    return ["Toutes", ...Array.from(set).sort((a, b) => a.localeCompare(b, "fr"))];
  }, [flows]);

  const activeSkillFilter = skillFilters.includes(skillFilter) ? skillFilter : "Toutes";

  const hexRadius = 46;
  const spacing = 58;
  const cols = Math.max(2, Math.ceil(Math.sqrt(departments.length * 1.5)));

  const { positions, viewBox } = useMemo(() => {
    const map = new Map<string, { x: number; y: number }>();
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;

    departments.forEach((dept, i) => {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const pos = hexCenter(col, row, spacing);
      map.set(dept, pos);
      minX = Math.min(minX, pos.x - hexRadius);
      maxX = Math.max(maxX, pos.x + hexRadius);
      minY = Math.min(minY, pos.y - hexRadius);
      maxY = Math.max(maxY, pos.y + hexRadius);
    });

    const pad = 28;
    if (!Number.isFinite(minX)) {
      return { positions: map, viewBox: "0 0 300 180" };
    }
    return {
      positions: map,
      viewBox: `${minX - pad} ${minY - pad} ${maxX - minX + pad * 2} ${maxY - minY + pad * 2}`,
    };
  }, [departments, cols]);

  const filteredFlows = useMemo(() => {
    if (activeSkillFilter === "Toutes") return flows;
    return flows.filter((f) => f.skill_name === activeSkillFilter);
  }, [flows, activeSkillFilter]);

  // Agrège les flux par paire (source, target)
  const aggregated = useMemo(() => {
    const map = new Map<
      string,
      { source: string; target: string; count: number; resolved: number; rerouted: number }
    >();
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

  // Détecte les silos : départements sans aucun flux entrant/sortant sur le filtre actif
  const connectedDepts = useMemo(() => {
    const set = new Set<string>();
    for (const f of aggregated) {
      set.add(f.source);
      set.add(f.target);
    }
    return set;
  }, [aggregated]);

  // Indicateur réel et anonymisé de concentration : compétences orientées vers 1 seul département cible
  const singleTargetSkillsByDept = useMemo(() => {
    const targetsBySkill = new Map<string, Set<string>>();
    for (const f of filteredFlows) {
      if (!f.skill_name || f.solicitation_count <= 0) continue;
      const set = targetsBySkill.get(f.skill_name) ?? new Set<string>();
      set.add(f.target_department_name);
      targetsBySkill.set(f.skill_name, set);
    }
    const result = new Map<string, number>();
    for (const targets of targetsBySkill.values()) {
      if (targets.size === 1) {
        const onlyDept = targets.values().next().value;
        if (onlyDept) {
          result.set(onlyDept, (result.get(onlyDept) ?? 0) + 1);
        }
      }
    }
    return result;
  }, [filteredFlows]);

  const totalSingleTargetSkills = useMemo(
    () => Array.from(singleTargetSkillsByDept.values()).reduce((acc, n) => acc + n, 0),
    [singleTargetSkillsByDept],
  );

  const maxCount = Math.max(1, ...aggregated.map((f) => f.count));

  return (
    <div className="stack">
      <div className="row-between">
        <div className="row">
          <strong>Filtre compétence :</strong>
          {skillFilters.map((sk) => (
            <button
              key={sk}
              type="button"
              className={activeSkillFilter === sk ? "primary" : undefined}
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
            checked={concentrationView}
            onChange={(e) => setConcentrationView(e.target.checked)}
          />
          <span>Vue concentration (mono-cible)</span>
        </label>
      </div>

      <div className="hive-container">
        <svg
          viewBox={viewBox}
          width="100%"
          style={{ maxWidth: "700px", display: "block", margin: "0 auto" }}
          role="img"
          aria-label="Graphe hexagonal des flux inter-départements"
        >
          <defs>
            <marker
              id="hive-arrow"
              markerWidth="7"
              markerHeight="7"
              refX="6"
              refY="3.5"
              orient="auto"
            >
              <path d="M0,0 L7,3.5 L0,7 Z" fill="#495057" />
            </marker>
          </defs>

          {/* Hexagones des départements */}
          {departments.map((dept, idx) => {
            const pos = positions.get(dept);
            if (!pos) return null;
            const isSilo = !connectedDepts.has(dept);
            const concentratedCount = singleTargetSkillsByDept.get(dept) ?? 0;
            const isConcentrated = concentrationView && concentratedCount > 0;
            const color = colorForDepartment(dept, idx);
            const pts = hexPoints(pos.x, pos.y, hexRadius - 2);
            const lines = splitLabel(dept);
            return (
              <g key={dept} className={`hive-hex ${isSilo ? "hive-hex-silo" : ""}`}>
                <polygon
                  points={pts}
                  fill={color}
                  fillOpacity={isSilo ? 0.14 : 0.88}
                  stroke={isConcentrated ? "#D48E15" : isSilo ? "#adb5bd" : color}
                  strokeWidth={isConcentrated ? 3 : isSilo ? 1.5 : 2}
                  className={isConcentrated ? "hive-bus-factor-pulse" : undefined}
                />
                <text
                  x={pos.x}
                  y={lines.length === 1 ? pos.y + 2 : pos.y - 4}
                  textAnchor="middle"
                  fontSize="8.5"
                  fill={isSilo ? "#495057" : "#fff"}
                  fontWeight="600"
                >
                  {lines.map((line, lIdx) => (
                    <tspan key={lIdx} x={pos.x} dy={lIdx === 0 ? 0 : 10}>
                      {line}
                    </tspan>
                  ))}
                </text>
                {isSilo ? (
                  <text
                    x={pos.x}
                    y={pos.y + (lines.length === 1 ? 15 : 18)}
                    textAnchor="middle"
                    fontSize="7.5"
                    fill="#6c757d"
                  >
                    silo
                  </text>
                ) : null}
                {isConcentrated ? (
                  <text
                    x={pos.x}
                    y={pos.y + (lines.length === 1 ? 15 : 18)}
                    textAnchor="middle"
                    fontSize="7"
                    fill="#fff3bf"
                    fontWeight="700"
                  >
                    {concentratedCount} comp. mono-cible
                  </text>
                ) : null}
                <title>
                  {dept}
                  {isSilo ? " — aucun flux sur ce filtre" : ""}
                  {concentratedCount > 0
                    ? ` — unique cible sur ${concentratedCount} compétence(s)`
                    : ""}
                </title>
              </g>
            );
          })}

          {/* Liens (arcs) orientés entre hexagones */}
          {aggregated.map((f, idx) => {
            const src = positions.get(f.source);
            const tgt = positions.get(f.target);
            if (!src || !tgt) return null;
            const strokeWidth = 1.5 + (f.count / maxCount) * 4.5;
            const resolutionRate = f.count > 0 ? f.resolved / f.count : 0;
            const color =
              resolutionRate >= 0.66 ? "#2f9e44" : resolutionRate >= 0.33 ? "#D48E15" : "#e03131";
            const opacity = 0.55 + (f.count / maxCount) * 0.4;

            if (f.source === f.target) {
              const loopY = src.y - hexRadius;
              return (
                <g key={`${f.source}-${f.target}-${idx}`}>
                  <path
                    d={`M ${src.x - 10} ${loopY + 4} C ${src.x - 24} ${loopY - 22}, ${src.x + 24} ${loopY - 22}, ${src.x + 10} ${loopY + 4}`}
                    fill="none"
                    stroke={color}
                    strokeWidth={strokeWidth}
                    strokeOpacity={opacity}
                    markerEnd="url(#hive-arrow)"
                  />
                  <title>{`Interne ${f.source} : ${f.count} sollicitation(s) · ${f.resolved} résolue(s) · ${f.rerouted} redirigée(s)`}</title>
                </g>
              );
            }

            const dx = tgt.x - src.x;
            const dy = tgt.y - src.y;
            const dist = Math.max(1, Math.hypot(dx, dy));
            const ux = dx / dist;
            const uy = dy / dist;
            const edgeOffset = Math.min(hexRadius - 6, dist * 0.38);
            const startX = src.x + ux * edgeOffset;
            const startY = src.y + uy * edgeOffset;
            const endX = tgt.x - ux * (edgeOffset + 4);
            const endY = tgt.y - uy * (edgeOffset + 4);
            // Légère courbure perpendiculaire pour séparer A→B et B→A
            const nx = -uy;
            const ny = ux;
            const curve = 14;
            const midX = (startX + endX) / 2 + nx * curve;
            const midY = (startY + endY) / 2 + ny * curve;

            return (
              <g key={`${f.source}-${f.target}-${idx}`}>
                <path
                  d={`M ${startX} ${startY} Q ${midX} ${midY} ${endX} ${endY}`}
                  fill="none"
                  stroke={color}
                  strokeWidth={strokeWidth}
                  strokeOpacity={opacity}
                  markerEnd="url(#hive-arrow)"
                />
                <title>{`${f.source} → ${f.target} : ${f.count} sollicitation(s) · ${f.resolved} résolue(s) · ${f.rerouted} redirigée(s)`}</title>
              </g>
            );
          })}
        </svg>
      </div>

      <div className="row-between">
        <small className="muted">
          {aggregated.length} lien(s) actif(s) · Épaisseur = volume · Teinte = taux de résolution
          (vert ≥ 66 %, ambre ≥ 33 %, rouge &lt; 33 %)
        </small>
        {concentrationView ? (
          <Badge tone={totalSingleTargetSkills > 0 ? "warn" : "ok"}>
            {totalSingleTargetSkills > 0
              ? `${totalSingleTargetSkills} compétence(s) orientée(s) vers un seul département — aucun nom exposé`
              : "Aucune concentration mono-département détectée sur ce filtre"}
          </Badge>
        ) : null}
      </div>
    </div>
  );
}
