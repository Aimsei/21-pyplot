import { useMemo, useState } from "react";
import { Badge } from "../../../shared/components/Badge";
import { Icon } from "../../../shared/components/Icon";

export interface DepartmentFlow {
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
  /** Liste complète des services de l'organisation (permet de repérer les équipes isolées). */
  departmentNames?: string[];
}

interface AggregatedEdge {
  source: string;
  target: string;
  count: number;
  resolved: number;
  rerouted: number;
}

/** Retourne les coordonnées (x, y) d'un hexagone dans une disposition équilibrée. */
function computePositions(
  departments: string[],
  hexRadius: number,
): { positions: Map<string, { x: number; y: number }>; viewBox: string } {
  const map = new Map<string, { x: number; y: number }>();

  if (departments.length === 0) {
    return { positions: map, viewBox: "0 0 400 220" };
  }

  if (departments.length <= 7) {
    // Disposition circulaire harmonieuse autour du centre (idéale pour 2 à 7 services)
    const ringRadius = departments.length <= 3 ? 115 : departments.length <= 5 ? 140 : 158;
    departments.forEach((dept, idx) => {
      if (departments.length === 7 && idx === 0) {
        map.set(dept, { x: 0, y: 0 });
        return;
      }
      const ringCount = departments.length === 7 ? 6 : departments.length;
      const ringIdx = departments.length === 7 ? idx - 1 : idx;
      const angle = (Math.PI * 2 * ringIdx) / ringCount - Math.PI / 2;
      map.set(dept, {
        x: Math.cos(angle) * ringRadius,
        y: Math.sin(angle) * ringRadius * 0.86,
      });
    });
  } else {
    // Grille hexagonale aérée pour les grandes organisations
    const spacing = 84;
    const cols = Math.max(3, Math.ceil(Math.sqrt(departments.length * 1.4)));
    departments.forEach((dept, i) => {
      const col = i % cols;
      const row = Math.floor(i / cols);
      map.set(dept, {
        x: spacing * Math.sqrt(3) * (col + (row % 2) * 0.5),
        y: spacing * 1.55 * row,
      });
    });
  }

  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  for (const pos of map.values()) {
    minX = Math.min(minX, pos.x - hexRadius);
    maxX = Math.max(maxX, pos.x + hexRadius);
    minY = Math.min(minY, pos.y - hexRadius);
    maxY = Math.max(maxY, pos.y + hexRadius);
  }

  const pad = 42;
  return {
    positions: map,
    viewBox: `${minX - pad} ${minY - pad} ${maxX - minX + pad * 2} ${maxY - minY + pad * 2}`,
  };
}

/** Génère les points d'un polygone hexagonal (pointe en haut). */
function hexPoints(cx: number, cy: number, size: number): string {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const angle = (Math.PI / 180) * (60 * i - 30);
    pts.push(`${(cx + size * Math.cos(angle)).toFixed(1)},${(cy + size * Math.sin(angle)).toFixed(1)}`);
  }
  return pts.join(" ");
}

/** Découpe un nom de service sur 1 ou 2 lignes lisibles dans une alvéole SVG. */
function splitLabel(label: string, maxChars = 14): string[] {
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

function escapeCsvCell(value: string | number | null): string {
  const str = value === null ? "" : String(value);
  if (str.includes(",") || str.includes('"') || str.includes("\n")) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function downloadCsv(flows: DepartmentFlow[], filename: string): void {
  const header = [
    "semaine",
    "service_source",
    "service_cible",
    "sujet",
    "echanges",
    "resolus",
    "rediriges",
  ];
  const rows = flows.map((f) =>
    [
      f.period_week,
      f.source_department_name,
      f.target_department_name,
      f.skill_name ?? "Général",
      f.solicitation_count,
      f.resolved_count,
      f.rerouted_count,
    ]
      .map(escapeCsvCell)
      .join(","),
  );
  const csvContent = `\uFEFF${[header.join(","), ...rows].join("\n")}\n`;
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

/**
 * Carte interactive en alvéoles des échanges anonymisés entre services,
 * accompagnée d'un panneau de synthèse actionnable et d'un export CSV local.
 */
export function HiveFlowGraph({ flows, departmentNames = [] }: HiveFlowGraphProps) {
  const [skillFilter, setSkillFilter] = useState("Tous");
  const [selectedDept, setSelectedDept] = useState<string | null>(null);

  const departments = useMemo(() => {
    const set = new Set<string>(departmentNames);
    for (const f of flows) {
      set.add(f.source_department_name);
      set.add(f.target_department_name);
    }
    return Array.from(set).sort((a, b) => a.localeCompare(b, "fr"));
  }, [departmentNames, flows]);

  const skillOptions = useMemo(() => {
    const set = new Set<string>();
    for (const f of flows) {
      if (f.skill_name) set.add(f.skill_name);
    }
    return Array.from(set).sort((a, b) => a.localeCompare(b, "fr"));
  }, [flows]);

  const activeSkillFilter =
    skillFilter === "Tous" || skillOptions.includes(skillFilter) ? skillFilter : "Tous";

  const filteredFlows = useMemo(() => {
    if (activeSkillFilter === "Tous") return flows;
    return flows.filter((f) => f.skill_name === activeSkillFilter);
  }, [flows, activeSkillFilter]);

  const aggregated = useMemo<AggregatedEdge[]>(() => {
    const map = new Map<string, AggregatedEdge>();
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
    return Array.from(map.values()).sort((a, b) => b.count - a.count);
  }, [filteredFlows]);

  const deptStats = useMemo(() => {
    const stats = new Map<string, { sent: number; received: number; total: number }>();
    for (const dept of departments) {
      stats.set(dept, { sent: 0, received: 0, total: 0 });
    }
    for (const e of aggregated) {
      const s = stats.get(e.source) ?? { sent: 0, received: 0, total: 0 };
      s.sent += e.count;
      s.total += e.count;
      stats.set(e.source, s);

      if (e.target !== e.source) {
        const t = stats.get(e.target) ?? { sent: 0, received: 0, total: 0 };
        t.received += e.count;
        t.total += e.count;
        stats.set(e.target, t);
      } else {
        s.received += e.count;
      }
    }
    return stats;
  }, [departments, aggregated]);

  const totalExchanges = useMemo(
    () => aggregated.reduce((acc, e) => acc + e.count, 0),
    [aggregated],
  );
  const totalResolved = useMemo(
    () => aggregated.reduce((acc, e) => acc + e.resolved, 0),
    [aggregated],
  );
  const resolutionRate = totalExchanges > 0 ? Math.round((totalResolved / totalExchanges) * 100) : 0;

  const siloDepartments = useMemo(
    () => departments.filter((d) => (deptStats.get(d)?.total ?? 0) === 0),
    [departments, deptStats],
  );

  const topTopics = useMemo(() => {
    const counts = new Map<string, number>();
    for (const f of filteredFlows) {
      if (!f.skill_name) continue;
      counts.set(f.skill_name, (counts.get(f.skill_name) ?? 0) + f.solicitation_count);
    }
    return Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 4);
  }, [filteredFlows]);

  const activeSelectedDept =
    selectedDept && departments.includes(selectedDept) ? selectedDept : null;

  const connectedToSelected = useMemo(() => {
    if (!activeSelectedDept) return new Set<string>();
    const set = new Set<string>([activeSelectedDept]);
    for (const e of aggregated) {
      if (e.source === activeSelectedDept) set.add(e.target);
      if (e.target === activeSelectedDept) set.add(e.source);
    }
    return set;
  }, [activeSelectedDept, aggregated]);

  const selectedDeptFlows = useMemo(() => {
    if (!activeSelectedDept) return [];
    return filteredFlows.filter(
      (f) =>
        f.source_department_name === activeSelectedDept ||
        f.target_department_name === activeSelectedDept,
    );
  }, [activeSelectedDept, filteredFlows]);

  const selectedDeptPartners = useMemo(() => {
    if (!activeSelectedDept) return [];
    const map = new Map<string, { partner: string; sent: number; received: number; total: number }>();
    for (const e of aggregated) {
      if (e.source === activeSelectedDept && e.target !== activeSelectedDept) {
        const cur = map.get(e.target) ?? { partner: e.target, sent: 0, received: 0, total: 0 };
        cur.sent += e.count;
        cur.total += e.count;
        map.set(e.target, cur);
      } else if (e.target === activeSelectedDept && e.source !== activeSelectedDept) {
        const cur = map.get(e.source) ?? { partner: e.source, sent: 0, received: 0, total: 0 };
        cur.received += e.count;
        cur.total += e.count;
        map.set(e.source, cur);
      }
    }
    return Array.from(map.values()).sort((a, b) => b.total - a.total);
  }, [activeSelectedDept, aggregated]);

  const hexRadius = 50;
  const { positions, viewBox } = useMemo(
    () => computePositions(departments, hexRadius),
    [departments],
  );
  const maxEdgeCount = Math.max(1, ...aggregated.map((e) => e.count));

  const exportRows = activeSelectedDept ? selectedDeptFlows : filteredFlows;

  return (
    <div className="stack">
      <div className="hive-toolbar">
        <div className="hive-toolbar-controls">
          <label className="sr-only" htmlFor="hive-skill-filter">
            Filtrer par sujet
          </label>
          <select
            id="hive-skill-filter"
            className="hive-skill-select"
            aria-label="Filtrer par sujet"
            value={activeSkillFilter}
            onChange={(e) => setSkillFilter(e.target.value)}
          >
            <option value="Tous">Tous les sujets ({skillOptions.length})</option>
            {skillOptions.map((sk) => (
              <option key={sk} value={sk}>
                {sk}
              </option>
            ))}
          </select>
          {activeSelectedDept ? (
            <button
              type="button"
              className="btn-sm ghost"
              onClick={() => setSelectedDept(null)}
            >
              Afficher tous les services
            </button>
          ) : (
            <small className="muted">Cliquez sur un service pour explorer ses échanges</small>
          )}
        </div>
        <button
          type="button"
          className="btn-sm"
          disabled={exportRows.length === 0}
          onClick={() =>
            downloadCsv(
              exportRows,
              activeSelectedDept
                ? `apix-echanges-${activeSelectedDept.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.csv`
                : "apix-echanges-services.csv",
            )
          }
        >
          <Icon name="copy" size={14} />
          <span>Exporter en CSV ({exportRows.length})</span>
        </button>
      </div>

      <div className="hive-dashboard">
        {/* Carte SVG en alvéoles */}
        <div className="hive-canvas">
          <div className="hive-container">
            <svg
              className="hive-svg"
              viewBox={viewBox}
              role="img"
              aria-label="Carte des échanges entre services"
            >
              <defs>
                <filter id="hive-shadow" x="-15%" y="-15%" width="130%" height="130%">
                  <feDropShadow dx="0" dy="3" stdDeviation="4" floodColor="#1E293B" floodOpacity="0.12" />
                </filter>
                <marker
                  id="hive-arrow-amber"
                  markerWidth="7"
                  markerHeight="7"
                  refX="6"
                  refY="3.5"
                  orient="auto"
                >
                  <path d="M0,0.5 L6.5,3.5 L0,6.5 Z" fill="#E29B35" />
                </marker>
                <marker
                  id="hive-arrow-slate"
                  markerWidth="7"
                  markerHeight="7"
                  refX="6"
                  refY="3.5"
                  orient="auto"
                >
                  <path d="M0,0.5 L6.5,3.5 L0,6.5 Z" fill="#64748B" />
                </marker>
              </defs>

              {/* Liens orientés entre services */}
              {aggregated.map((edge, idx) => {
                const src = positions.get(edge.source);
                const tgt = positions.get(edge.target);
                if (!src || !tgt) return null;

                const isHighlighted =
                  activeSelectedDept === null ||
                  edge.source === activeSelectedDept ||
                  edge.target === activeSelectedDept;
                const isPrimary =
                  activeSelectedDept !== null
                    ? isHighlighted
                    : edge.count >= Math.max(2, maxEdgeCount * 0.6);

                const strokeWidth = 1.8 + (edge.count / maxEdgeCount) * 3.4;
                const strokeColor = isPrimary ? "#E29B35" : "#64748B";
                const marker = isPrimary ? "url(#hive-arrow-amber)" : "url(#hive-arrow-slate)";

                if (edge.source === edge.target) {
                  const loopY = src.y - hexRadius;
                  return (
                    <g
                      key={`${edge.source}-${edge.target}-${idx}`}
                      className={isHighlighted ? undefined : "hive-edge-dimmed"}
                    >
                      <path
                        d={`M ${src.x - 14} ${loopY + 4} C ${src.x - 32} ${loopY - 26}, ${src.x + 32} ${loopY - 26}, ${src.x + 14} ${loopY + 4}`}
                        fill="none"
                        stroke={strokeColor}
                        strokeWidth={strokeWidth}
                        strokeLinecap="round"
                        markerEnd={marker}
                      />
                      <title>{`Interne ${edge.source} : ${edge.count} échange(s), ${edge.resolved} résolu(s)`}</title>
                    </g>
                  );
                }

                const dx = tgt.x - src.x;
                const dy = tgt.y - src.y;
                const dist = Math.max(1, Math.hypot(dx, dy));
                const ux = dx / dist;
                const uy = dy / dist;
                const edgeOffset = Math.min(hexRadius + 2, dist * 0.34);
                const startX = src.x + ux * edgeOffset;
                const startY = src.y + uy * edgeOffset;
                const endX = tgt.x - ux * (edgeOffset + 6);
                const endY = tgt.y - uy * (edgeOffset + 6);

                // Courbure douce pour distinguer les allers-retours
                const nx = -uy;
                const ny = ux;
                const curve = Math.min(26, dist * 0.14);
                const ctrlX = (startX + endX) / 2 + nx * curve;
                const ctrlY = (startY + endY) / 2 + ny * curve;
                // Point exact au milieu de la courbe de Bézier quadratique (t = 0.5)
                const labelX = 0.25 * startX + 0.5 * ctrlX + 0.25 * endX;
                const labelY = 0.25 * startY + 0.5 * ctrlY + 0.25 * endY;

                return (
                  <g
                    key={`${edge.source}-${edge.target}-${idx}`}
                    className={isHighlighted ? undefined : "hive-edge-dimmed"}
                  >
                    <path
                      d={`M ${startX.toFixed(1)} ${startY.toFixed(1)} Q ${ctrlX.toFixed(1)} ${ctrlY.toFixed(1)} ${endX.toFixed(1)} ${endY.toFixed(1)}`}
                      fill="none"
                      stroke={strokeColor}
                      strokeWidth={strokeWidth}
                      strokeLinecap="round"
                      strokeOpacity={isPrimary ? 0.92 : 0.6}
                      markerEnd={marker}
                    />
                    <circle
                      cx={labelX}
                      cy={labelY}
                      r="10"
                      fill="#FAF8F3"
                      stroke={strokeColor}
                      strokeWidth="1.5"
                    />
                    <text
                      x={labelX}
                      y={labelY + 3.5}
                      textAnchor="middle"
                      fontSize="9"
                      fontWeight="700"
                      fill="#1E293B"
                    >
                      {edge.count}
                    </text>
                    <title>{`${edge.source} → ${edge.target} : ${edge.count} échange(s), ${edge.resolved} résolu(s)`}</title>
                  </g>
                );
              })}

              {/* Alvéoles des services */}
              {departments.map((dept) => {
                const pos = positions.get(dept);
                if (!pos) return null;
                const stat = deptStats.get(dept) ?? { sent: 0, received: 0, total: 0 };
                const isSilo = stat.total === 0;
                const isSelected = activeSelectedDept === dept;
                const isDimmed =
                  activeSelectedDept !== null && !connectedToSelected.has(dept);

                const pts = hexPoints(pos.x, pos.y, hexRadius - 3);
                const haloPts = hexPoints(pos.x, pos.y, hexRadius + 3);
                const lines = splitLabel(dept);

                const fillColor = isSelected
                  ? "#E29B35"
                  : isSilo
                    ? "#FAF8F3"
                    : "#1E293B";
                const strokeColor = isSelected
                  ? "#1E293B"
                  : isSilo
                    ? "#94A3B8"
                    : "#334155";
                const textColor = isSelected || isSilo ? "#1E293B" : "#FAF8F3";
                const subTextColor = isSelected
                  ? "#1E293B"
                  : isSilo
                    ? "#64748B"
                    : "#E29B35";

                return (
                  <g
                    key={dept}
                    role="button"
                    tabIndex={0}
                    aria-pressed={isSelected}
                    aria-label={`${dept}, ${stat.total} échanges`}
                    className={`hive-hex ${isSilo ? "hive-hex-silo" : ""} ${isDimmed ? "hive-hex-dimmed" : ""}`.trim()}
                    onClick={() => setSelectedDept((cur) => (cur === dept ? null : dept))}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setSelectedDept((cur) => (cur === dept ? null : dept));
                      }
                    }}
                  >
                    {isSelected ? (
                      <polygon
                        points={haloPts}
                        fill="none"
                        stroke="#E29B35"
                        strokeWidth="2.5"
                        strokeOpacity="0.65"
                      />
                    ) : null}
                    <polygon
                      points={pts}
                      fill={fillColor}
                      stroke={strokeColor}
                      strokeWidth={isSelected ? 2.5 : isSilo ? 1.5 : 1.5}
                      filter={isSilo ? undefined : "url(#hive-shadow)"}
                    />
                    <text
                      x={pos.x}
                      y={lines.length === 1 ? pos.y - 3 : pos.y - 10}
                      textAnchor="middle"
                      fontSize="9.5"
                      fontWeight="700"
                      fill={textColor}
                    >
                      {lines.map((line, lIdx) => (
                        <tspan key={lIdx} x={pos.x} dy={lIdx === 0 ? 0 : 11}>
                          {line}
                        </tspan>
                      ))}
                    </text>
                    <text
                      x={pos.x}
                      y={pos.y + (lines.length === 1 ? 15 : 20)}
                      textAnchor="middle"
                      fontSize="8"
                      fontWeight="600"
                      fill={subTextColor}
                    >
                      {isSilo ? "Aucun échange" : `${stat.total} échange${stat.total > 1 ? "s" : ""}`}
                    </text>
                    <title>
                      {dept} : {stat.sent} envoyé(s), {stat.received} reçu(s)
                    </title>
                  </g>
                );
              })}
            </svg>
          </div>
        </div>

        {/* Panneau de synthèse & extraction */}
        <aside className="hive-insights" aria-label="Synthèse des échanges">
          <div className="hive-kpis">
            <div className="hive-kpi-box">
              <span className="hive-kpi-value">{totalExchanges}</span>
              <span className="hive-kpi-label">Échanges</span>
            </div>
            <div className="hive-kpi-box">
              <span className="hive-kpi-value">{totalExchanges > 0 ? `${resolutionRate} %` : "-"}</span>
              <span className="hive-kpi-label">Résolus</span>
            </div>
            <div className="hive-kpi-box">
              <span className="hive-kpi-value">{aggregated.length}</span>
              <span className="hive-kpi-label">Lien(s) actif(s)</span>
            </div>
          </div>

          {activeSelectedDept ? (
            <div className="stack-sm">
              <div className="row-between">
                <strong>{activeSelectedDept}</strong>
                <Badge tone="amber">
                  {(deptStats.get(activeSelectedDept)?.sent ?? 0)} envoyés ·{" "}
                  {(deptStats.get(activeSelectedDept)?.received ?? 0)} reçus
                </Badge>
              </div>
              {selectedDeptPartners.length === 0 ? (
                <small className="muted">
                  Aucun échange avec un autre service sur ce filtre.
                </small>
              ) : (
                <div className="hive-collab-list">
                  <small className="muted">Principaux services partenaires</small>
                  {selectedDeptPartners.slice(0, 4).map((p) => (
                    <div key={p.partner} className="hive-collab-item">
                      <div className="row-between">
                        <strong>{p.partner}</strong>
                        <span className="mono">{p.total}</span>
                      </div>
                      <progress
                        className="apix-progress apix-progress-amber"
                        value={p.total}
                        max={Math.max(1, selectedDeptPartners[0]?.total ?? 1)}
                      />
                      <small className="muted">
                        {p.sent} envoyé(s) · {p.received} reçu(s)
                      </small>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="stack-sm">
              <strong>Collaborations les plus actives</strong>
              {aggregated.length === 0 ? (
                <small className="muted">Aucun échange enregistré sur ce filtre.</small>
              ) : (
                <div className="hive-collab-list">
                  {aggregated.slice(0, 3).map((e) => {
                    const rate = e.count > 0 ? Math.round((e.resolved / e.count) * 100) : 0;
                    return (
                      <div key={`${e.source}-${e.target}`} className="hive-collab-item">
                        <div className="row-between">
                          <small>
                            <strong>{e.source}</strong> → <strong>{e.target}</strong>
                          </small>
                          <Badge tone="amber">{e.count}</Badge>
                        </div>
                        <progress
                          className="apix-progress apix-progress-amber"
                          value={e.count}
                          max={maxEdgeCount}
                        />
                        <small className="muted">{rate} % résolus</small>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {topTopics.length > 0 ? (
            <div className="stack-xs">
              <strong>Sujets les plus demandés</strong>
              <div className="row">
                {topTopics.map(([topic, count]) => (
                  <button
                    key={topic}
                    type="button"
                    className={activeSkillFilter === topic ? "primary btn-sm" : "btn-sm"}
                    onClick={() =>
                      setSkillFilter((cur) => (cur === topic ? "Tous" : topic))
                    }
                  >
                    {topic} ({count})
                  </button>
                ))}
              </div>
            </div>
          ) : null}

          {siloDepartments.length > 0 ? (
            <div className="card-amber stack-xs">
              <strong>Services sans échange ({siloDepartments.length})</strong>
              <small className="text-secondary">{siloDepartments.join(", ")}</small>
            </div>
          ) : null}
        </aside>
      </div>
    </div>
  );
}
