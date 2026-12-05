import { useState } from "react";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import {
  formatDate,
  formatPercent,
  roleLabel,
} from "../../../shared/services/formatters";
import type { UserRole } from "../../../shared/types/api";
import { useManagerWorkspace } from "../hooks/useManagerWorkspace";

export function ManagerPage() {
  const config = useRuntimeConfig();
  const vm = useManagerWorkspace(config.manager_validation_required ? "ideas" : "jobs");

  const [decisionComments, setDecisionComments] = useState<Record<string, string>>({});

  // Formulaire fiche de poste
  const [jdDept, setJdDept] = useState("");
  const [jdTitle, setJdTitle] = useState("");
  const [jdSummary, setJdSummary] = useState("");
  const [jdResp, setJdResp] = useState("");
  const [editingJobId, setEditingJobId] = useState<string | null>(null);

  // Formulaire onboarding collaborateur
  const [uEmail, setUEmail] = useState("");
  const [uName, setUName] = useState("");
  const [uRole, setURole] = useState<UserRole>("employee");
  const [uLevel, setULevel] = useState(2);
  const [uDept, setUDept] = useState("");
  const [uJob, setUJob] = useState("");
  const [uGroups, setUGroups] = useState<string[]>([]);
  const [uDepart, setUDepart] = useState("");

  const [departDrafts, setDepartDrafts] = useState<Record<string, string>>({});

  return (
    <div className="stack">
      <header>
        <h1>Espace Manager</h1>
        <p className="muted">
          Délégation des tâches structurantes : fiches de poste, onboarding d&apos;équipe,
          validation des idées et kit de passation avant départ. Aucun classement individuel de
          performance n&apos;est exposé (RGPD/CSE).
        </p>
      </header>

      <div className="tabs" role="tablist">
        {config.manager_validation_required || vm.pendingIdeas.length > 0 ? (
          <button
            type="button"
            role="tab"
            aria-selected={vm.tab === "ideas"}
            onClick={() => vm.setTab("ideas")}
          >
            File de validation idées ({vm.pendingIdeas.length})
          </button>
        ) : null}
        <button
          type="button"
          role="tab"
          aria-selected={vm.tab === "jobs"}
          onClick={() => vm.setTab("jobs")}
        >
          Fiches de poste ({vm.jobs.length})
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={vm.tab === "team"}
          onClick={() => vm.setTab("team")}
        >
          Onboarding &amp; Équipe ({vm.users.length})
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={vm.tab === "handover"}
          onClick={() => vm.setTab("handover")}
        >
          Kit de passation
        </button>
      </div>

      {vm.error ? <Alert tone="error">{vm.error}</Alert> : null}
      {vm.notice ? <Alert tone="ok">{vm.notice}</Alert> : null}

      {vm.loading ? (
        <p className="muted">Chargement…</p>
      ) : vm.tab === "ideas" ? (
        <section className="stack">
          <small className="muted">
            Workflow runtime :{" "}
            <strong>
              {config.manager_validation_required
                ? "Validation manager obligatoire"
                : "Base ouverte (validation désactivée)"}
            </strong>
          </small>
          {vm.pendingIdeas.length === 0 ? (
            <p className="card-muted muted">Aucune idée en attente de validation.</p>
          ) : (
            vm.pendingIdeas.map((idea) => (
              <article key={idea.id} className="card stack">
                <div className="row-between">
                  <h3>{idea.title}</h3>
                  <Badge tone="warn">{idea.status_label}</Badge>
                </div>
                <small className="muted">
                  Initiateur : <strong>{idea.created_by_name}</strong> ({idea.department_name}) ·
                  Déposée le {formatDate(idea.created_at)}
                </small>
                <p>{idea.public_summary}</p>
                {idea.full_description ? <p className="muted">{idea.full_description}</p> : null}
                <input
                  type="text"
                  placeholder="Commentaire de validation (ou motif obligatoire si rejet/archivage)…"
                  value={decisionComments[idea.id] ?? ""}
                  onChange={(e) =>
                    setDecisionComments((prev) => ({ ...prev, [idea.id]: e.target.value }))
                  }
                />
                <div className="row">
                  <button
                    type="button"
                    className="primary"
                    onClick={() =>
                      void vm.decideIdea(idea.id, "approve_idea", decisionComments[idea.id] ?? "")
                    }
                  >
                    Approuver en « Idée »
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      void vm.decideIdea(
                        idea.id,
                        "approve_scoping",
                        decisionComments[idea.id] ?? "",
                      )
                    }
                  >
                    Passer « En cadrage »
                  </button>
                  <button
                    type="button"
                    className="danger"
                    onClick={() =>
                      void vm.decideIdea(idea.id, "reject_archive", decisionComments[idea.id] ?? "")
                    }
                  >
                    Rejeter &amp; Archiver
                  </button>
                </div>
              </article>
            ))
          )}
        </section>
      ) : vm.tab === "jobs" ? (
        <div className="stack">
          <form
            className="card stack"
            onSubmit={(e) => {
              e.preventDefault();
              if (editingJobId) {
                void vm.updateJob(editingJobId, jdTitle, jdSummary, jdResp);
                setEditingJobId(null);
              } else {
                const targetDept = jdDept || vm.departments[0]?.id || "";
                void vm.createJob(targetDept, jdTitle, jdSummary, jdResp);
              }
              setJdTitle("");
              setJdSummary("");
              setJdResp("");
            }}
          >
            <h2>{editingJobId ? "Modifier la fiche de poste" : "Nouvelle fiche de poste"}</h2>
            <div className="grid-2">
              {!editingJobId ? (
                <label className="field">
                  <span>Département *</span>
                  <select
                    required
                    value={jdDept || vm.departments[0]?.id || ""}
                    onChange={(e) => setJdDept(e.target.value)}
                  >
                    {vm.departments.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name}
                      </option>
                    ))}
                  </select>
                </label>
              ) : null}
              <label className="field">
                <span>Intitulé du poste *</span>
                <input
                  type="text"
                  required
                  value={jdTitle}
                  onChange={(e) => setJdTitle(e.target.value)}
                  placeholder="Ex : Ingénieur Sûreté de Fonctionnement"
                />
              </label>
            </div>
            <label className="field">
              <span>Résumé (vectorisé localement) *</span>
              <textarea
                required
                value={jdSummary}
                onChange={(e) => setJdSummary(e.target.value)}
              />
            </label>
            <label className="field">
              <span>Responsabilités principales</span>
              <textarea value={jdResp} onChange={(e) => setJdResp(e.target.value)} />
            </label>
            <div className="row">
              <button type="submit" className="primary">
                {editingJobId ? "Enregistrer & re-vectoriser" : "Créer & vectoriser"}
              </button>
              {editingJobId ? (
                <button
                  type="button"
                  onClick={() => {
                    setEditingJobId(null);
                    setJdTitle("");
                    setJdSummary("");
                    setJdResp("");
                  }}
                >
                  Annuler
                </button>
              ) : null}
            </div>
          </form>

          <div className="card table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Intitulé</th>
                  <th>Département</th>
                  <th>Résumé</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {vm.jobs.map((jd) => (
                  <tr key={jd.id}>
                    <td>
                      <strong>{jd.title}</strong>
                    </td>
                    <td>{jd.department_name}</td>
                    <td>{jd.summary}</td>
                    <td>
                      <button
                        type="button"
                        onClick={() => {
                          setEditingJobId(jd.id);
                          setJdTitle(jd.title);
                          setJdSummary(jd.summary);
                          setJdResp(jd.responsibilities);
                        }}
                      >
                        Modifier
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : vm.tab === "team" ? (
        <div className="stack">
          <form
            className="card stack"
            onSubmit={(e) => {
              e.preventDefault();
              void vm.onboardUser({
                email: uEmail,
                full_name: uName,
                role: uRole,
                hierarchy_level: uLevel,
                department_id: uDept || vm.departments[0]?.id || "",
                job_description_id: uJob || null,
                group_ids: uGroups,
                departure_date: uDepart || null,
              });
              setUEmail("");
              setUName("");
              setUDepart("");
              setUGroups([]);
            }}
          >
            <h2>Onboarder un collaborateur</h2>
            <div className="grid-2">
              <label className="field">
                <span>Nom complet *</span>
                <input
                  type="text"
                  required
                  value={uName}
                  onChange={(e) => setUName(e.target.value)}
                />
              </label>
              <label className="field">
                <span>Adresse e-mail interne *</span>
                <input
                  type="email"
                  required
                  value={uEmail}
                  onChange={(e) => setUEmail(e.target.value)}
                  placeholder="prenom.nom@demo.local"
                />
              </label>
              <label className="field">
                <span>Rôle</span>
                <select value={uRole} onChange={(e) => setURole(e.target.value as UserRole)}>
                  <option value="intern">Stagiaire</option>
                  <option value="employee">Collaborateur</option>
                  <option value="expert">Expert</option>
                  <option value="manager">Manager</option>
                  <option value="director">Directeur</option>
                </select>
              </label>
              <label className="field">
                <span>Niveau hiérarchique (1–6, matrice urgences)</span>
                <input
                  type="number"
                  min={1}
                  max={6}
                  value={uLevel}
                  onChange={(e) => setULevel(Number(e.target.value))}
                />
              </label>
              <label className="field">
                <span>Département *</span>
                <select
                  value={uDept || vm.departments[0]?.id || ""}
                  onChange={(e) => setUDept(e.target.value)}
                >
                  {vm.departments.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span>Fiche de poste</span>
                <select value={uJob} onChange={(e) => setUJob(e.target.value)}>
                  <option value="">Non assignée</option>
                  {vm.jobs.map((jd) => (
                    <option key={jd.id} value={jd.id}>
                      {jd.title} ({jd.department_name})
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span>Date de départ / fin de stage (optionnel)</span>
                <input
                  type="date"
                  value={uDepart}
                  onChange={(e) => setUDepart(e.target.value)}
                />
              </label>
            </div>
            <fieldset>
              <legend>Groupes d&apos;habilitation (par défaut GRP_ALL)</legend>
              <div className="row">
                {vm.groups.map((g) => (
                  <label key={g.id} className="inline-check">
                    <input
                      type="checkbox"
                      checked={uGroups.includes(g.id)}
                      onChange={() =>
                        setUGroups((prev) =>
                          prev.includes(g.id) ? prev.filter((x) => x !== g.id) : [...prev, g.id],
                        )
                      }
                    />
                    <span className="mono">{g.code}</span>
                  </label>
                ))}
              </div>
            </fieldset>
            <div>
              <button type="submit" className="primary">
                Ajouter le collaborateur
              </button>
            </div>
          </form>

          <div className="card table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Collaborateur</th>
                  <th>Rôle</th>
                  <th>Département &amp; Poste</th>
                  <th>Groupes ACL</th>
                  <th>Date départ / mobilité</th>
                </tr>
              </thead>
              <tbody>
                {vm.users.map((u) => {
                  const val = departDrafts[u.id] ?? u.departure_date ?? "";
                  return (
                    <tr key={u.id}>
                      <td>
                        <strong>{u.full_name}</strong>
                        <br />
                        <small className="mono muted">{u.email}</small>
                      </td>
                      <td>
                        {roleLabel(u.role)} (niv. {u.hierarchy_level})
                      </td>
                      <td>
                        {u.department_name}
                        <br />
                        <small className="muted">{u.job_title ?? "—"}</small>
                      </td>
                      <td className="mono">{u.group_codes.join(", ") || "—"}</td>
                      <td>
                        <div className="row">
                          <input
                            type="date"
                            value={val}
                            onChange={(e) =>
                              setDepartDrafts((prev) => ({ ...prev, [u.id]: e.target.value }))
                            }
                            style={{ width: "auto" }}
                          />
                          <button
                            type="button"
                            onClick={() => void vm.setDepartureDate(u.id, val)}
                          >
                            OK
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <section className="stack">
          <div className="card row">
            <label className="field" style={{ flex: "1 1 300px" }}>
              <span>Sélectionner un collaborateur (départ, mobilité ou fin de stage)</span>
              <select
                value={vm.selectedHandoverUserId}
                onChange={(e) => vm.setSelectedHandoverUserId(e.target.value)}
              >
                <option value="">Choisir un collaborateur…</option>
                {vm.users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.department_name})
                    {u.departure_date ? ` — Départ ${formatDate(u.departure_date)}` : ""}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              className="primary"
              disabled={!vm.selectedHandoverUserId}
              onClick={() => void vm.generateHandover(vm.selectedHandoverUserId)}
            >
              Générer le kit de passation
            </button>
          </div>

          {vm.handoverKit ? (
            <article className="card stack">
              <div className="row-between">
                <div>
                  <h2>Kit de passation — {vm.handoverKit.full_name}</h2>
                  <small className="muted">
                    {vm.handoverKit.job_title ?? "—"} · {vm.handoverKit.department_name}
                    {vm.handoverKit.departure_date
                      ? ` · Départ prévu le ${formatDate(vm.handoverKit.departure_date)}`
                      : ""}
                  </small>
                </div>
                <small className="muted">Filtré selon vos habilitations ACL</small>
              </div>

              <div>
                <strong>Compétences validées ({vm.handoverKit.validated_skills.length}) :</strong>
                <div className="row" style={{ marginTop: "0.3rem" }}>
                  {vm.handoverKit.validated_skills.map((s) => (
                    <Badge key={s}>{s}</Badge>
                  ))}
                </div>
              </div>

              <div>
                <strong>Projets actifs accessibles ({vm.handoverKit.initiatives.length}) :</strong>
                {vm.handoverKit.initiatives.length === 0 ? (
                  <p className="muted">Aucun projet actif accessible.</p>
                ) : (
                  <ul>
                    {vm.handoverKit.initiatives.map((it) => (
                      <li key={it.id}>
                        <strong>{it.title}</strong> — {it.status} ({it.roles.join(", ")})
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div>
                <strong>
                  Questions récurrentes dont il/elle est référent(e) (
                  {vm.handoverKit.recurring_questions.length}) :
                </strong>
                {vm.handoverKit.recurring_questions.length === 0 ? (
                  <p className="muted">Aucune question enregistrée.</p>
                ) : (
                  <ul>
                    {vm.handoverKit.recurring_questions.map((q) => (
                      <li key={q.id}>
                        {q.question_text} <Badge>Utilité : {q.usefulness_score}</Badge>{" "}
                        {q.has_resolution_notes ? (
                          <Badge tone="ok">Compte-rendu présent</Badge>
                        ) : (
                          <Badge tone="warn">Sans compte-rendu</Badge>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div>
                <strong>Successeurs suggérés (recouvrement compétences) :</strong>
                {vm.handoverKit.suggested_successors.length === 0 ? (
                  <p className="muted">Aucun successeur identifié.</p>
                ) : (
                  <div className="table-wrap" style={{ marginTop: "0.4rem" }}>
                    <table>
                      <thead>
                        <tr>
                          <th>Collaborateur</th>
                          <th>Département</th>
                          <th>Recouvrement</th>
                          <th>Compétences partagées</th>
                        </tr>
                      </thead>
                      <tbody>
                        {vm.handoverKit.suggested_successors.map((s) => (
                          <tr key={s.user_id}>
                            <td>
                              <strong>{s.full_name}</strong>
                              <br />
                              <small className="muted">{s.job_title ?? "—"}</small>
                            </td>
                            <td>
                              {s.department_name}{" "}
                              {s.same_department ? <Badge tone="ok">Même service</Badge> : null}
                            </td>
                            <td className="mono">{formatPercent(s.overlap_ratio)}</td>
                            <td>{s.shared_skills.join(", ")}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </article>
          ) : null}
        </section>
      )}
    </div>
  );
}
