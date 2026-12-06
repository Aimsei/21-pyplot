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
  const { push } = useToast();

  const [purgeDialogOpen, setPurgeDialogOpen] = useState(false);
  const [sortKey, setSortKey] = useState<FlowSortKey>("solicitation_count");
  const [sortDesc, setSortDesc] = useState(true);

  useEffect(() => {
    if (vm.notice) {
      push(vm.notice, "ok");
    }
  }, [vm.notice, push]);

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

  if (vm.loading) return <SkeletonList count={4} label="Chargement des données…" />;

  return (
    <div className="stack">
      <header className="page-header">
        <div>
          <h1>Administration &amp; Conformité</h1>
          <p className="page-subtitle">
            Suivez les échanges anonymisés entre équipes, vérifiez la santé de la plateforme et
            pilotez la conformité RGPD.
          </p>
        </div>
        <button type="button" onClick={() => void vm.reload()}>
          Actualiser
        </button>
      </header>

      {vm.error ? <Alert tone="error">{vm.error}</Alert> : null}

      {vm.diagnostics ? (
        <>
          {/* Statut plateforme simplifié */}
          <section className="grid-4" aria-label="État de la plateforme">
            <div className="card-kpi">
              <span className="card-kpi-label">Base de données</span>
              <div className="mt-1">
                <Badge tone={vm.diagnostics.db_status === "ok" ? "ok" : "danger"}>
                  {vm.diagnostics.db_status === "ok" ? "Opérationnelle" : vm.diagnostics.db_status}
                </Badge>
              </div>
            </div>
            <div className="card-kpi">
              <span className="card-kpi-label">Moteur de recherche local</span>
              <div className="mt-1">
                {vm.diagnostics.embeddings && vm.diagnostics.pgvector_enabled ? (
                  <Badge tone="ok">Actif (hors ligne)</Badge>
                ) : (
                  <Badge tone="danger">Indisponible</Badge>
                )}
              </div>
            </div>
            <div className="card-kpi">
              <span className="card-kpi-label">Garantie CSE</span>
              <div className="mt-1">
                <Badge tone={vm.diagnostics.individual_rankings_exposed ? "warn" : "info"}>
                  {vm.diagnostics.individual_rankings_exposed
                    ? "Classement actif"
                    : "Aucun classement individuel"}
                </Badge>
              </div>
            </div>
            <div className="card-kpi">
              <span className="card-kpi-label">Purge nominative</span>
              <div className="mt-1">
                <Badge tone={vm.diagnostics.solicitations_pending_purge > 0 ? "warn" : "ok"}>
                  {vm.diagnostics.solicitations_pending_purge === 0
                    ? "À jour"
                    : `${vm.diagnostics.solicitations_pending_purge} à purger`}
                </Badge>
              </div>
            </div>
          </section>

          {/* La Ruche des Relations en vedette */}
          <section className="card stack">
            <div className="stack-xs">
              <h2>La Ruche des échanges</h2>
              <small className="muted">
                Vue anonymisée de l&apos;entraide entre services (aucun nom de personne n&apos;est
                affiché).
              </small>
            </div>
            {vm.diagnostics.recent_department_flows.length === 0 ? (
              <p className="muted mb-0">
                Aucun échange agrégé pour le moment. Lancez la mise à jour des statistiques
                ci-dessous.
              </p>
            ) : (
              <HiveFlowGraph
                flows={vm.diagnostics.recent_department_flows}
                departmentNames={vm.departments.map((d) => d.name)}
              />
            )}
            {sortedFlows.length > 0 ? (
              <details>
                <summary>Voir le tableau détaillé ({sortedFlows.length} lignes)</summary>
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
                            Service demandeur{" "}
                            {sortKey === "source_department_name" ? (sortDesc ? "↓" : "↑") : ""}
                          </button>
                        </th>
                        <th>Service aidant</th>
                        <th>Sujet</th>
                        <th>
                          <button
                            type="button"
                            className="th-sort-btn"
                            onClick={() => toggleSort("solicitation_count")}
                          >
                            Échanges {sortKey === "solicitation_count" ? (sortDesc ? "↓" : "↑") : ""}
                          </button>
                        </th>
                        <th>
                          <button
                            type="button"
                            className="th-sort-btn"
                            onClick={() => toggleSort("resolved_count")}
                          >
                            Résolus {sortKey === "resolved_count" ? (sortDesc ? "↓" : "↑") : ""}
                          </button>
                        </th>
                        <th>Redirigés</th>
                      </tr>
                    </thead>
                    <tbody>
                      {sortedFlows.map((f, idx) => (
                        <tr key={`${f.period_week}-${f.source_department_name}-${idx}`}>
                          <td className="mono">{f.period_week}</td>
                          <td>{f.source_department_name}</td>
                          <td>{f.target_department_name}</td>
                          <td>{f.skill_name ?? "-"}</td>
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

          {/* Conformité RGPD & maintenance */}
          <section className="card stack-sm">
            <h2>Conformité RGPD &amp; Maintenance</h2>
            <div className="row-between">
              <div className="row-md">
                <span>
                  À anonymiser (&gt; {config.solicitation_nominative_ttl_days} jours) :{" "}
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
                    className="danger btn-sm"
                    disabled={vm.busy}
                    onClick={() => setPurgeDialogOpen(true)}
                  >
                    <Icon name="shield" size={14} />
                    <span>Lancer la purge RGPD</span>
                  </button>
                  <button
                    type="button"
                    className="btn-sm"
                    disabled={vm.busy}
                    onClick={() => void vm.triggerMaintenance()}
                  >
                    Actualiser les statistiques
                  </button>
                </div>
              ) : (
                <small className="muted">Réservé aux administrateurs.</small>
              )}
            </div>
          </section>
        </>
      ) : null}

      {/* Règles & paramètres techniques */}
      {vm.activeConfig ? (
        <section className="card stack">
          <h2>Règles actives de l&apos;organisation</h2>
          <RuntimeConfigVisualizer activeConfig={vm.activeConfig} />
          {vm.diagnostics ? (
            <details>
              <summary>
                Connecteurs internes ({vm.diagnostics.inbound_connectors.length})
              </summary>
              <div className="table-wrap mt-2">
                <table>
                  <thead>
                    <tr>
                      <th>Connecteur</th>
                      <th>Activé</th>
                      <th>Fréquence</th>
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
            </details>
          ) : null}
        </section>
      ) : null}

      <ConfirmDialog
        open={purgeDialogOpen}
        title="Confirmer la purge RGPD ?"
        tone="danger"
        confirmLabel="Lancer la purge"
        confirmDisabled={vm.busy}
        description={
          <>
            Cette action anonymise définitivement les noms associés aux demandes de plus de{" "}
            <strong>{config.solicitation_nominative_ttl_days} jours</strong>.
            <br />
            <br />
            Demandes concernées :{" "}
            <strong className="mono">
              {vm.diagnostics?.solicitations_pending_purge ?? 0}
            </strong>
            . Les statistiques globales entre services sont conservées.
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
