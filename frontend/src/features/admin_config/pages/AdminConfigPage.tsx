import { useEffect, useMemo, useState } from "react";
import { useAuth } from "../../../app/providers/AuthProvider";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import { ConfirmDialog } from "../../../shared/components/ConfirmDialog";
import { Icon } from "../../../shared/components/Icon";
import { SkeletonList } from "../../../shared/components/Skeleton";
import { useToast } from "../../../shared/components/ToastProvider";
import { HiveFlowGraph } from "../components/HiveFlowGraph";
import { RuntimeConfigVisualizer } from "../components/RuntimeConfigVisualizer";
import { useAdminConfig } from "../hooks/useAdminConfig";

type FlowSortKey = "period_week" | "source_department_name" | "solicitation_count" | "resolved_count";

export function AdminConfigPage() {
  const { user } = useAuth();
  const config = useRuntimeConfig();
  const vm = useAdminConfig();
  const toast = useToast();

  const [purgeDialogOpen, setPurgeDialogOpen] = useState(false);
  const [sortKey, setSortKey] = useState<FlowSortKey>("solicitation_count");
  const [sortDesc, setSortDesc] = useState(true);

  useEffect(() => {
    if (vm.notice) {
      toast.push(vm.notice, "ok");
    }
  }, [vm.notice, toast]);

  const sortedFlows = useMemo(() => {
    const raw = vm.diagnostics?.recent_department_flows ?? [];
    return [...raw].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      const cmp =
        typeof av === "number" && typeof bv === "number"
          ? av - bv
          : String(av).localeCompare(String(bv), "fr");
      return sortDesc ? -cmp : cmp;
    });
  }, [vm.diagnostics?.recent_department_flows, sortKey, sortDesc]);

  const maxFlowCount = useMemo(
    () => Math.max(1, ...sortedFlows.map((f) => f.solicitation_count)),
    [sortedFlows],
  );

  const toggleSort = (key: FlowSortKey) => {
    if (sortKey === key) setSortDesc((v) => !v);
    else {
      setSortKey(key);
      setSortDesc(key === "solicitation_count" || key === "resolved_count");
    }
  };

  if (vm.loading) return <SkeletonList count={4} label="Chargement des diagnostics…" />;

  return (
    <div className="stack">
      <header className="page-header">
        <div>
          <h1>Configuration Runtime &amp; Conformité RGPD/CSE</h1>
          <p className="page-subtitle">
            Visualisation lecture seule de <code>build.yaml</code> (figé au build) et{" "}
            <code>runtime.yaml</code> (monté en volume Docker). Aucun secret n&apos;est exposé.
          </p>
        </div>
        <button type="button" onClick={() => void vm.reload()}>
          Rafraîchir
        </button>
      </header>

      {vm.error ? <Alert tone="error">{vm.error}</Alert> : null}

      {vm.diagnostics ? (
        <>
          {/* Cartes de statut santé */}
          <section className="grid-4" aria-label="Santé des services locaux">
            <div className="card-kpi">
              <span className="card-kpi-label">PostgreSQL</span>
              <div className="mt-1">
                <Badge tone={vm.diagnostics.db_status === "ok" ? "ok" : "danger"}>
                  {vm.diagnostics.db_status}
                </Badge>
              </div>
            </div>
            <div className="card-kpi">
              <span className="card-kpi-label">Extension pgvector</span>
              <div className="mt-1">
                <Badge tone={vm.diagnostics.pgvector_enabled ? "ok" : "danger"}>
                  {vm.diagnostics.pgvector_enabled ? "Actif" : "Absent"}
                </Badge>
              </div>
            </div>
            <div className="card-kpi">
              <span className="card-kpi-label">Embeddings offline</span>
              <div className="mt-1">
                {vm.diagnostics.embeddings ? (
                  <Badge tone="ok">
                    {vm.diagnostics.embeddings.provider} · {vm.diagnostics.embeddings.dimension}d
                  </Badge>
                ) : (
                  <Badge tone="danger">Indisponible</Badge>
                )}
              </div>
              {vm.diagnostics.embeddings ? (
                <small className="mono muted mt-1">{vm.diagnostics.embeddings.model}</small>
              ) : null}
            </div>
            <div className="card-kpi">
              <span className="card-kpi-label">Garantie CSE</span>
              <div className="mt-1">
                <Badge tone={vm.diagnostics.individual_rankings_exposed ? "warn" : "info"}>
                  {vm.diagnostics.individual_rankings_exposed
                    ? "Actif"
                    : "0 classement individuel"}
                </Badge>
              </div>
            </div>
          </section>

          <section className="card card-compact row" aria-label="Volumétrie locale">
            {Object.entries(vm.diagnostics.totals).map(([k, v]) => (
              <span key={k} className="badge">
                <span>{k} :</span>
                <strong className="mono">{v}</strong>
              </span>
            ))}
          </section>

          {/* Conformité RGPD/CSE avec dialogue de confirmation avant purge */}
          <section className="card stack-sm">
            <h2>Conformité RGPD/CSE &amp; Maintenance</h2>
            <div className="row-between">
              <div className="row-md">
                <span>
                  Éligibles à la purge nominative (&gt; {config.solicitation_nominative_ttl_days} j)
                  :{" "}
                  <Badge
                    tone={vm.diagnostics.solicitations_pending_purge > 0 ? "warn" : "ok"}
                  >
                    {vm.diagnostics.solicitations_pending_purge}
                  </Badge>
                </span>
                <span>
                  Déjà anonymisées :{" "}
                  <Badge tone="info">{vm.diagnostics.solicitations_anonymized}</Badge>
                </span>
              </div>
              {user?.is_admin ? (
                <div className="row">
                  <button
                    type="button"
                    className="danger"
                    disabled={vm.busy}
                    onClick={() => setPurgeDialogOpen(true)}
                  >
                    <Icon name="shield" size={15} />
                    <span>Exécuter la purge RGPD</span>
                  </button>
                  <button
                    type="button"
                    disabled={vm.busy}
                    onClick={() => void vm.triggerMaintenance()}
                  >
                    Exécuter maintenance &amp; agrégats
                  </button>
                </div>
              ) : (
                <small className="muted">
                  Déclenchement manuel réservé au rôle Administrateur.
                </small>
              )}
            </div>
          </section>

          <section className="card stack-sm">
            <h2>Connecteurs entrants SI (couche 20 %)</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Connecteur</th>
                    <th>Activé</th>
                    <th>Planification (cron)</th>
                    <th>État</th>
                  </tr>
                </thead>
                <tbody>
                  {vm.diagnostics.inbound_connectors.map((c) => (
                    <tr key={c.name}>
                      <td className="mono">{c.name}</td>
                      <td>
                        <Badge tone={c.enabled ? "ok" : "neutral"}>
                          {c.enabled ? "Oui" : "Non"}
                        </Badge>
                      </td>
                      <td className="mono">{c.schedule_cron}</td>
                      <td className="mono">{c.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="card stack">
            <h2>La Ruche des Relations — Flux inter-départements anonymisés</h2>
            {vm.diagnostics.recent_department_flows.length === 0 ? (
              <p className="muted mb-0">
                Aucun agrégat calculé pour l&apos;instant (exécutez la tâche de maintenance).
              </p>
            ) : (
              <HiveFlowGraph
                flows={vm.diagnostics.recent_department_flows}
                departmentNames={vm.departments.map((d) => d.name)}
              />
            )}
            {sortedFlows.length > 0 ? (
              <details>
                <summary>Données brutes agrégées (tableau triable — {sortedFlows.length})</summary>
                <div className="table-wrap mt-2">
                  <table>
                    <thead>
                      <tr>
                        <th>
                          <button
                            type="button"
                            className="th-sort-btn"
                            onClick={() => toggleSort("period_week")}
                          >
                            Semaine {sortKey === "period_week" ? (sortDesc ? "↓" : "↑") : ""}
                          </button>
                        </th>
                        <th>
                          <button
                            type="button"
                            className="th-sort-btn"
                            onClick={() => toggleSort("source_department_name")}
                          >
                            Source{" "}
                            {sortKey === "source_department_name" ? (sortDesc ? "↓" : "↑") : ""}
                          </button>
                        </th>
                        <th>Cible</th>
                        <th>Compétence</th>
                        <th>
                          <button
                            type="button"
                            className="th-sort-btn"
                            onClick={() => toggleSort("solicitation_count")}
                          >
                            Volume {sortKey === "solicitation_count" ? (sortDesc ? "↓" : "↑") : ""}
                          </button>
                        </th>
                        <th>
                          <button
                            type="button"
                            className="th-sort-btn"
                            onClick={() => toggleSort("resolved_count")}
                          >
                            Résolues {sortKey === "resolved_count" ? (sortDesc ? "↓" : "↑") : ""}
                          </button>
                        </th>
                        <th>Redirigées</th>
                      </tr>
                    </thead>
                    <tbody>
                      {sortedFlows.map((f, idx) => (
                        <tr key={`${f.period_week}-${f.source_department_name}-${idx}`}>
                          <td className="mono">{f.period_week}</td>
                          <td>{f.source_department_name}</td>
                          <td>{f.target_department_name}</td>
                          <td>{f.skill_name ?? "—"}</td>
                          <td>
                            <div className="progress-inline-cell">
                              <progress
                                className="apix-progress"
                                value={f.solicitation_count}
                                max={maxFlowCount}
                              />
                              <span className="mono">{f.solicitation_count}</span>
                            </div>
                          </td>
                          <td className="mono">{f.resolved_count}</td>
                          <td className="mono">{f.rerouted_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            ) : null}
          </section>
        </>
      ) : null}

      {vm.activeConfig ? (
        <section className="card stack">
          <h2>Configuration runtime.yaml (modèle 80/20)</h2>
          <RuntimeConfigVisualizer activeConfig={vm.activeConfig} />
          <details>
            <summary>Configuration BUILD embarquée (JSON brut, figée au build)</summary>
            <pre className="code-block mt-2">
              {JSON.stringify(vm.activeConfig.build, null, 2)}
            </pre>
          </details>
        </section>
      ) : null}

      <ConfirmDialog
        open={purgeDialogOpen}
        title="Confirmer la purge nominative RGPD/CSE ?"
        tone="danger"
        confirmLabel="Lancer la purge RGPD"
        confirmDisabled={vm.busy}
        description={
          <>
            Cette opération irréversible anonymise les identifiants nominatifs (
            <code>requester_id</code> et <code>target_user_id</code>) des sollicitations antérieures
            au TTL configuré (<strong>{config.solicitation_nominative_ttl_days} jours</strong>).
            <br />
            <br />
            Lignes actuellement éligibles :{" "}
            <strong className="mono">
              {vm.diagnostics?.solicitations_pending_purge ?? 0}
            </strong>
            . Les agrégats départementaux anonymisés sont préservés.
          </>
        }
        onCancel={() => setPurgeDialogOpen(false)}
        onConfirm={() => {
          setPurgeDialogOpen(false);
          void vm.triggerPurge();
        }}
      />
    </div>
  );
}
