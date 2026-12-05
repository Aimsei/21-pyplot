import { useAuth } from "../../../app/providers/AuthProvider";
import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import { useAdminConfig } from "../hooks/useAdminConfig";

export function AdminConfigPage() {
  const { user } = useAuth();
  const vm = useAdminConfig();

  if (vm.loading) return <p className="muted">Chargement des diagnostics…</p>;

  return (
    <div className="stack">
      <header className="row-between">
        <div>
          <h1>Configuration Runtime &amp; Conformité RGPD/CSE</h1>
          <p className="muted">
            Visualisation lecture seule des fichiers <code>build.yaml</code> (figé au build) et{" "}
            <code>runtime.yaml</code> (monté en volume Docker). Aucun secret n&apos;est exposé.
          </p>
        </div>
        <button type="button" onClick={() => void vm.reload()}>
          Rafraîchir
        </button>
      </header>

      {vm.error ? <Alert tone="error">{vm.error}</Alert> : null}
      {vm.notice ? <Alert tone="ok">{vm.notice}</Alert> : null}

      {vm.diagnostics ? (
        <>
          <section className="card stack">
            <h2>Santé des services (100 % local / Air-Gapped)</h2>
            <div className="row">
              <Badge tone={vm.diagnostics.db_status === "ok" ? "ok" : "danger"}>
                PostgreSQL : {vm.diagnostics.db_status}
              </Badge>
              <Badge tone={vm.diagnostics.pgvector_enabled ? "ok" : "danger"}>
                pgvector : {vm.diagnostics.pgvector_enabled ? "actif" : "absent"}
              </Badge>
              {vm.diagnostics.embeddings ? (
                <Badge tone="ok">
                  Embeddings : {vm.diagnostics.embeddings.provider} /{" "}
                  {vm.diagnostics.embeddings.model} ({vm.diagnostics.embeddings.dimension}d, offline)
                </Badge>
              ) : (
                <Badge tone="danger">
                  Embeddings indisponible : {vm.diagnostics.embeddings_error ?? "erreur"}
                </Badge>
              )}
              <Badge tone="info">
                Classements individuels exposés :{" "}
                {vm.diagnostics.individual_rankings_exposed ? "OUI" : "NON (verrouillé RGPD/CSE)"}
              </Badge>
            </div>

            <div className="row">
              {Object.entries(vm.diagnostics.totals).map(([k, v]) => (
                <span key={k} className="card-muted" style={{ marginBottom: 0 }}>
                  <small className="muted">{k}</small>: <strong>{v}</strong>
                </span>
              ))}
            </div>
          </section>

          <section className="card stack">
            <h2>Tâches de conformité RGPD/CSE &amp; Maintenance</h2>
            <div className="row-between">
              <div>
                Sollicitations éligibles à la purge nominative (&gt; TTL) :{" "}
                <Badge
                  tone={vm.diagnostics.solicitations_pending_purge > 0 ? "warn" : "ok"}
                >
                  {vm.diagnostics.solicitations_pending_purge}
                </Badge>{" "}
                · Déjà anonymisées :{" "}
                <Badge tone="info">{vm.diagnostics.solicitations_anonymized}</Badge>
              </div>
              {user?.is_admin ? (
                <div className="row">
                  <button
                    type="button"
                    className="primary"
                    disabled={vm.busy}
                    onClick={() => void vm.triggerPurge()}
                  >
                    Exécuter la purge RGPD maintenant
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

          <section className="card stack">
            <h2>Connecteurs entrants SI (couche 20 %)</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Connecteur</th>
                    <th>Activé</th>
                    <th>Cron</th>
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
            <h2>Flux inter-départements anonymisés (préparation Graphe Phase 3)</h2>
            {vm.diagnostics.recent_department_flows.length === 0 ? (
              <p className="muted">
                Aucun agrégat calculé pour l&apos;instant (exécutez la tâche de maintenance).
              </p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Semaine</th>
                      <th>Département source</th>
                      <th>Département cible</th>
                      <th>Compétence</th>
                      <th>Sollicitations</th>
                      <th>Résolues</th>
                      <th>Redirigées</th>
                    </tr>
                  </thead>
                  <tbody>
                    {vm.diagnostics.recent_department_flows.map((f, idx) => (
                      <tr key={`${f.period_week}-${idx}`}>
                        <td className="mono">{f.period_week}</td>
                        <td>{f.source_department_name}</td>
                        <td>{f.target_department_name}</td>
                        <td>{f.skill_name ?? "—"}</td>
                        <td>{f.solicitation_count}</td>
                        <td>{f.resolved_count}</td>
                        <td>{f.rerouted_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      ) : null}

      {vm.activeConfig ? (
        <section className="grid-2">
          <div className="card stack">
            <h2>Configuration RUNTIME active</h2>
            <small className="mono muted">
              SHA-256 : {vm.activeConfig.runtime_config_hash.slice(0, 20)}…
            </small>
            <pre className="code-block">{JSON.stringify(vm.activeConfig.runtime, null, 2)}</pre>
          </div>
          <div className="card stack">
            <h2>Configuration BUILD embarquée</h2>
            <small className="muted">Figée au `docker build` (immuable au runtime)</small>
            <pre className="code-block">{JSON.stringify(vm.activeConfig.build, null, 2)}</pre>
          </div>
        </section>
      ) : null}
    </div>
  );
}
