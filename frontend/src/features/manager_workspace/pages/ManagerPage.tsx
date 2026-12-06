import { useEffect, useMemo, useState } from "react";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Alert } from "../../../shared/components/Alert";
import { AvatarHex } from "../../../shared/components/AvatarHex";
import { Badge } from "../../../shared/components/Badge";
import { ConfirmDialog } from "../../../shared/components/ConfirmDialog";
import { Drawer } from "../../../shared/components/Drawer";
import { Icon } from "../../../shared/components/Icon";
import { SkeletonList } from "../../../shared/components/Skeleton";
import { useToast } from "../../../shared/components/ToastProvider";
import { handleTablistKeyDown } from "../../../shared/hooks/useTablistKeys";
import {
  formatDate,
  formatPercent,
  roleLabel,
} from "../../../shared/services/formatters";
import type { Initiative, SimilarityCheckResponse, UserRole } from "../../../shared/types/api";
import { initiativesService } from "../../initiatives/services/initiativesService";
import { useManagerWorkspace, type ManagerTab } from "../hooks/useManagerWorkspace";

function daysUntilDate(iso: string | null): number | null {
  if (!iso) return null;
  const target = new Date(iso).getTime();
  if (Number.isNaN(target)) return null;
  return Math.ceil((target - Date.now()) / (1000 * 60 * 60 * 24));
}

export function ManagerPage() {
  const config = useRuntimeConfig();
  const vm = useManagerWorkspace(config.manager_validation_required ? "ideas" : "jobs");
  const { push } = useToast();

  useEffect(() => {
    if (vm.notice) {
      push(vm.notice, "ok");
    }
  }, [vm.notice, push]);

  const [decisionComments, setDecisionComments] = useState<Record<string, string>>({});
  const [ideaSimById, setIdeaSimById] = useState<Record<string, SimilarityCheckResponse>>({});
  const [simCheckingId, setSimCheckingId] = useState<string | null>(null);
  const [rejectTarget, setRejectTarget] = useState<Initiative | null>(null);

  // Tiroir fiche de poste
  const [jobDrawerOpen, setJobDrawerOpen] = useState(false);
  const [jdDept, setJdDept] = useState("");
  const [jdTitle, setJdTitle] = useState("");
  const [jdSummary, setJdSummary] = useState("");
  const [jdResp, setJdResp] = useState("");
  const [editingJobId, setEditingJobId] = useState<string | null>(null);

  // Tiroir onboarding & filtre tableau équipe
  const [onboardDrawerOpen, setOnboardDrawerOpen] = useState(false);
  const [teamSearch, setTeamSearch] = useState("");
  const [uEmail, setUEmail] = useState("");
  const [uName, setUName] = useState("");
  const [uRole, setURole] = useState<UserRole>("employee");
  const [uLevel, setULevel] = useState(2);
  const [uDept, setUDept] = useState("");
  const [uJob, setUJob] = useState("");
  const [uGroups, setUGroups] = useState<string[]>([]);
  const [uDepart, setUDepart] = useState("");

  const [departDrafts, setDepartDrafts] = useState<Record<string, string>>({});

  const showIdeasTab = config.manager_validation_required || vm.pendingIdeas.length > 0;
  const visibleTabs = useMemo<ManagerTab[]>(
    () => (showIdeasTab ? ["ideas", "jobs", "team", "handover"] : ["jobs", "team", "handover"]),
    [showIdeasTab],
  );

  const filteredUsers = useMemo(() => {
    const q = teamSearch.trim().toLowerCase();
    if (!q) return vm.users;
    return vm.users.filter((u) =>
      `${u.full_name} ${u.email} ${u.department_name} ${u.job_title ?? ""} ${u.group_codes.join(" ")}`
        .toLowerCase()
        .includes(q),
    );
  }, [vm.users, teamSearch]);

  const checkIdeaDuplicates = async (idea: Initiative) => {
    setSimCheckingId(idea.id);
    try {
      const res = await initiativesService.checkSimilarity({
        title: idea.title,
        public_summary: idea.public_summary,
        exclude_initiative_id: idea.id,
      });
      setIdeaSimById((prev) => ({ ...prev, [idea.id]: res }));
    } catch {
      push("Impossible de vérifier les doublons pour cette idée.", "error");
    } finally {
      setSimCheckingId(null);
    }
  };

  const openNewJobDrawer = () => {
    setEditingJobId(null);
    setJdDept(vm.departments[0]?.id ?? "");
    setJdTitle("");
    setJdSummary("");
    setJdResp("");
    setJobDrawerOpen(true);
  };

  const openEditJobDrawer = (jd: {
    id: string;
    title: string;
    summary: string;
    responsibilities: string;
  }) => {
    setEditingJobId(jd.id);
    setJdTitle(jd.title);
    setJdSummary(jd.summary);
    setJdResp(jd.responsibilities);
    setJobDrawerOpen(true);
  };

  const rejectReason = rejectTarget ? (decisionComments[rejectTarget.id] ?? "").trim() : "";

  const sortedRecurringQuestions = useMemo(() => {
    if (!vm.handoverKit) return [];
    // Met en tête les questions sans compte-rendu à documenter avant départ
    return [...vm.handoverKit.recurring_questions].sort(
      (a, b) => Number(a.has_resolution_notes) - Number(b.has_resolution_notes),
    );
  }, [vm.handoverKit]);

  return (
    <div className="stack">
      <header className="page-header no-print">
        <div>
          <h1>Espace Manager</h1>
          <p className="page-subtitle">
            Délégation des tâches structurantes : validation des idées, fiches de poste, onboarding
            d&apos;équipe et kit de passation. Aucun classement individuel de performance
            n&apos;est exposé (RGPD/CSE).
          </p>
        </div>
      </header>

      <div
        className="tabs no-print"
        role="tablist"
        aria-label="Sections manager"
        onKeyDown={(e) => handleTablistKeyDown(e, visibleTabs, vm.tab, vm.setTab)}
      >
        {showIdeasTab ? (
          <button
            type="button"
            role="tab"
            aria-selected={vm.tab === "ideas"}
            onClick={() => vm.setTab("ideas")}
          >
            File de validation ({vm.pendingIdeas.length})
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
          Équipe &amp; Onboarding ({vm.users.length})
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

      {vm.loading ? (
        <SkeletonList count={3} label="Chargement de l'espace manager…" />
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
            vm.pendingIdeas.map((idea) => {
              const sim = ideaSimById[idea.id];
              return (
                <article key={idea.id} className="card stack-sm">
                  <div className="row-between-top">
                    <div className="stack-xs">
                      <h3>{idea.title}</h3>
                      <small className="muted">
                        Initiateur : <strong>{idea.created_by_name}</strong> ({idea.department_name}
                        ) · Déposée le {formatDate(idea.created_at)}
                      </small>
                    </div>
                    <div className="row">
                      <Badge tone="warn">{idea.status_label}</Badge>
                      <button
                        type="button"
                        className="btn-sm"
                        disabled={simCheckingId === idea.id}
                        onClick={() => void checkIdeaDuplicates(idea)}
                      >
                        <Icon name="search" size={13} />
                        <span>
                          {simCheckingId === idea.id ? "Analyse…" : "Doublons potentiels ?"}
                        </span>
                      </button>
                    </div>
                  </div>
                  <p className="mb-0">{idea.public_summary}</p>
                  {idea.full_description ? (
                    <p className="muted mb-0">{idea.full_description}</p>
                  ) : null}

                  {sim ? (
                    <div className="card-muted stack-xs">
                      {sim.duplicates.length === 0 && sim.synergies.length === 0 ? (
                        <small className="text-ok">
                          Aucun doublon ni synergie forte détecté sur vos droits ACL.
                        </small>
                      ) : (
                        <>
                          <div className="row">
                            {sim.duplicates.length > 0 ? (
                              <Badge tone="danger">
                                {sim.duplicates.length} doublon(s) probable(s)
                              </Badge>
                            ) : null}
                            {sim.synergies.length > 0 ? (
                              <Badge tone="warn">
                                {sim.synergies.length} synergie(s) potentielle(s)
                              </Badge>
                            ) : null}
                          </div>
                          {[...sim.duplicates, ...sim.synergies].slice(0, 3).map((m) => (
                            <small key={m.initiative_id} className="text-secondary">
                              • <strong>{m.title}</strong> ({formatPercent(m.similarity_score)} ·{" "}
                              {m.status_label})
                              {m.archive_reason ? ` · Motif : ${m.archive_reason}` : ""}
                            </small>
                          ))}
                        </>
                      )}
                    </div>
                  ) : null}

                  <input
                    type="text"
                    aria-label={`Commentaire ou motif pour ${idea.title}`}
                    placeholder="Commentaire de validation (ou motif obligatoire en cas de rejet/archivage)…"
                    value={decisionComments[idea.id] ?? ""}
                    onChange={(e) =>
                      setDecisionComments((prev) => ({ ...prev, [idea.id]: e.target.value }))
                    }
                  />
                  <div className="row">
                    <button
                      type="button"
                      className="primary btn-sm"
                      onClick={() =>
                        void vm.decideIdea(idea.id, "approve_idea", decisionComments[idea.id] ?? "")
                      }
                    >
                      <Icon name="check" size={14} />
                      <span>Approuver en « Idée »</span>
                    </button>
                    <button
                      type="button"
                      className="btn-sm"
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
                      className="danger btn-sm"
                      onClick={() => setRejectTarget(idea)}
                    >
                      <Icon name="x" size={14} />
                      <span>Rejeter &amp; Archiver</span>
                    </button>
                  </div>
                </article>
              );
            })
          )}
        </section>
      ) : vm.tab === "jobs" ? (
        <div className="stack">
          <div className="row-between">
            <small className="muted">
              Chaque fiche créée ou modifiée est automatiquement re-vectorisée localement.
            </small>
            <button type="button" className="primary" onClick={openNewJobDrawer}>
              <Icon name="plus" size={15} />
              <span>Nouvelle fiche de poste</span>
            </button>
          </div>

          <div className="card card-compact table-wrap">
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
                    <td className="text-secondary">{jd.summary}</td>
                    <td>
                      <button
                        type="button"
                        className="btn-sm"
                        onClick={() => openEditJobDrawer(jd)}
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
          <div className="row-between">
            <div className="grow">
              <label htmlFor="team-search" className="sr-only">
                Rechercher un collaborateur
              </label>
              <input
                id="team-search"
                type="search"
                placeholder="Filtrer par nom, e-mail, département, poste ou groupe ACL…"
                value={teamSearch}
                onChange={(e) => setTeamSearch(e.target.value)}
              />
            </div>
            <button
              type="button"
              className="primary"
              onClick={() => setOnboardDrawerOpen(true)}
            >
              <Icon name="plus" size={15} />
              <span>Onboarder un collaborateur</span>
            </button>
          </div>

          <div className="card card-compact table-wrap">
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
                {filteredUsers.map((u) => {
                  const val = departDrafts[u.id] ?? u.departure_date ?? "";
                  const daysLeft = daysUntilDate(u.departure_date);
                  const departingSoon = daysLeft !== null && daysLeft <= 60;
                  return (
                    <tr key={u.id}>
                      <td>
                        <div className="user-cell">
                          <AvatarHex name={u.full_name} size="sm" />
                          <div className="user-cell-info">
                            <span className="user-cell-name">{u.full_name}</span>
                            <small className="user-cell-email mono">{u.email}</small>
                          </div>
                        </div>
                      </td>
                      <td>
                        {roleLabel(u.role)}{" "}
                        <small className="muted mono">(niv. {u.hierarchy_level})</small>
                      </td>
                      <td>
                        {u.department_name}
                        <br />
                        <small className="muted">{u.job_title ?? "-"}</small>
                      </td>
                      <td className="mono">{u.group_codes.join(", ") || "-"}</td>
                      <td>
                        <div className="stack-xs">
                          <div className="row-nowrap">
                            <input
                              type="date"
                              className="w-auto"
                              aria-label={`Date de départ de ${u.full_name}`}
                              value={val}
                              onChange={(e) =>
                                setDepartDrafts((prev) => ({ ...prev, [u.id]: e.target.value }))
                              }
                            />
                            <button
                              type="button"
                              className="btn-sm"
                              onClick={() => void vm.setDepartureDate(u.id, val)}
                            >
                              OK
                            </button>
                          </div>
                          {departingSoon ? (
                            <div className="row">
                              <Badge tone="amber">
                                {daysLeft < 0
                                  ? "Échéance passée"
                                  : `Départ dans ${daysLeft} j`}
                              </Badge>
                              <button
                                type="button"
                                className="btn-sm ghost"
                                onClick={() => {
                                  vm.setSelectedHandoverUserId(u.id);
                                  vm.setTab("handover");
                                  void vm.generateHandover(u.id);
                                }}
                              >
                                Préparer la passation →
                              </button>
                            </div>
                          ) : null}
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
          <div className="card card-compact row no-print">
            <label className="field grow">
              <span>Sélectionner un collaborateur (départ, mobilité ou fin de stage)</span>
              <select
                value={vm.selectedHandoverUserId}
                onChange={(e) => vm.setSelectedHandoverUserId(e.target.value)}
              >
                <option value="">Choisir un collaborateur…</option>
                {vm.users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.department_name})
                    {u.departure_date ? ` · Départ ${formatDate(u.departure_date)}` : ""}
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
              Générer le kit
            </button>
          </div>

          {vm.handoverKit ? (
            <article className="card stack">
              <div className="row-between-top">
                <div className="row-md">
                  <AvatarHex name={vm.handoverKit.full_name} size="lg" />
                  <div className="stack-xs">
                    <h2>Kit de passation : {vm.handoverKit.full_name}</h2>
                    <small className="text-secondary">
                      {vm.handoverKit.job_title ? `${vm.handoverKit.job_title} · ` : ""}
                      {vm.handoverKit.department_name}
                      {vm.handoverKit.departure_date
                        ? ` · Départ prévu le ${formatDate(vm.handoverKit.departure_date)}`
                        : ""}
                    </small>
                    <small className="muted">
                      Généré le {formatDate(vm.handoverKit.generated_at)} · Filtré selon vos
                      habilitations ACL
                    </small>
                  </div>
                </div>
                <button
                  type="button"
                  className="no-print"
                  onClick={() => window.print()}
                >
                  <Icon name="printer" size={15} />
                  <span>Imprimer / Exporter PDF</span>
                </button>
              </div>

              <div className="stack-xs">
                <strong>
                  Compétences validées ({vm.handoverKit.validated_skills.length})
                </strong>
                <div className="row">
                  {vm.handoverKit.validated_skills.map((s) => (
                    <Badge key={s}>{s}</Badge>
                  ))}
                </div>
              </div>

              <div className="stack-xs">
                <strong>
                  Projets actifs accessibles ({vm.handoverKit.initiatives.length})
                </strong>
                {vm.handoverKit.initiatives.length === 0 ? (
                  <p className="muted mb-0">Aucun projet actif accessible.</p>
                ) : (
                  <ul className="clean-list">
                    {vm.handoverKit.initiatives.map((it) => (
                      <li key={it.id}>
                        <strong>{it.title}</strong> · <Badge tone="info">{it.status}</Badge>{" "}
                        <small className="muted">({it.roles.join(", ")})</small>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="stack-xs">
                <strong>
                  Questions récurrentes ({sortedRecurringQuestions.length})
                </strong>
                <small className="muted">
                  Les questions sans compte-rendu sont listées en priorité afin de documenter
                  l&apos;essentiel avant le départ.
                </small>
                {sortedRecurringQuestions.length === 0 ? (
                  <p className="muted mb-0">Aucune question enregistrée.</p>
                ) : (
                  <ul className="unstyled-list mt-1">
                    {sortedRecurringQuestions.map((q) => (
                      <li key={q.id} className="card-muted row-between">
                        <span>{q.question_text}</span>
                        <div className="row">
                          <Badge>Utilité : {q.usefulness_score}</Badge>
                          {q.has_resolution_notes ? (
                            <Badge tone="ok">Documentée</Badge>
                          ) : (
                            <Badge tone="amber">À documenter avant départ</Badge>
                          )}
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="stack-xs">
                <strong>Successeurs suggérés (recouvrement de compétences)</strong>
                {vm.handoverKit.suggested_successors.length === 0 ? (
                  <p className="muted mb-0">Aucun successeur identifié.</p>
                ) : (
                  <div className="table-wrap mt-1">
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
                              <div className="user-cell">
                                <AvatarHex name={s.full_name} size="sm" />
                                <div className="user-cell-info">
                                  <span className="user-cell-name">{s.full_name}</span>
                                  <small className="user-cell-email">{s.job_title ?? "-"}</small>
                                </div>
                              </div>
                            </td>
                            <td>
                              {s.department_name}{" "}
                              {s.same_department ? <Badge tone="ok">Même service</Badge> : null}
                            </td>
                            <td>
                              <div className="progress-inline-cell">
                                <progress
                                  className="apix-progress apix-progress-ok"
                                  value={Math.round(s.overlap_ratio * 100)}
                                  max={100}
                                />
                                <span className="mono">{formatPercent(s.overlap_ratio)}</span>
                              </div>
                            </td>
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

      {/* Tiroir création / édition fiche de poste */}
      <Drawer
        open={jobDrawerOpen}
        title={editingJobId ? "Modifier la fiche de poste" : "Nouvelle fiche de poste"}
        subtitle="Le résumé et les responsabilités sont vectorisés localement."
        onClose={() => setJobDrawerOpen(false)}
      >
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            if (editingJobId) {
              void vm.updateJob(editingJobId, jdTitle, jdSummary, jdResp);
            } else {
              const targetDept = jdDept || vm.departments[0]?.id || "";
              void vm.createJob(targetDept, jdTitle, jdSummary, jdResp);
            }
            setJobDrawerOpen(false);
          }}
        >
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
          <label className="field">
            <span>Résumé (vectorisé localement) *</span>
            <textarea
              required
              rows={4}
              value={jdSummary}
              onChange={(e) => setJdSummary(e.target.value)}
            />
          </label>
          <label className="field">
            <span>Responsabilités principales</span>
            <textarea rows={4} value={jdResp} onChange={(e) => setJdResp(e.target.value)} />
          </label>
          <div className="row">
            <button type="submit" className="primary">
              {editingJobId ? "Enregistrer & re-vectoriser" : "Créer & vectoriser"}
            </button>
            <button type="button" onClick={() => setJobDrawerOpen(false)}>
              Annuler
            </button>
          </div>
        </form>
      </Drawer>

      {/* Tiroir onboarding collaborateur */}
      <Drawer
        open={onboardDrawerOpen}
        title="Onboarder un collaborateur"
        subtitle="Rattachement hiérarchique, fiche de poste et groupes d'habilitation ACL."
        onClose={() => setOnboardDrawerOpen(false)}
      >
        <form
          className="stack"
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
            setOnboardDrawerOpen(false);
          }}
        >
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
          <div className="grid-2">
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
              <span>Niveau hiérarchique (1–6)</span>
              <input
                type="number"
                min={1}
                max={6}
                value={uLevel}
                onChange={(e) => setULevel(Number(e.target.value))}
              />
            </label>
          </div>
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
          <fieldset>
            <legend>Groupes d&apos;habilitation (par défaut GRP_ALL)</legend>
            <div className="row-md mt-1">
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
          <div className="row">
            <button type="submit" className="primary">
              Ajouter le collaborateur
            </button>
            <button type="button" onClick={() => setOnboardDrawerOpen(false)}>
              Annuler
            </button>
          </div>
        </form>
      </Drawer>

      {/* Dialogue de confirmation destructive avant Rejeter & Archiver */}
      <ConfirmDialog
        open={rejectTarget !== null}
        title="Rejeter et archiver cette idée ?"
        tone="danger"
        confirmLabel="Confirmer l'archivage"
        confirmDisabled={config.require_archive_reason && rejectReason.length === 0}
        description={
          <>
            L&apos;idée <strong>« {rejectTarget?.title} »</strong> sera passée au statut{" "}
            <strong>Archivé</strong> (conservée pour la détection anti-doublons et la mémoire
            d&apos;entreprise).
          </>
        }
        onCancel={() => setRejectTarget(null)}
        onConfirm={() => {
          if (!rejectTarget) return;
          void vm.decideIdea(
            rejectTarget.id,
            "reject_archive",
            decisionComments[rejectTarget.id] ?? "",
          );
          setRejectTarget(null);
        }}
      >
        {rejectTarget ? (
          <label className="field">
            <span>
              Motif d&apos;archivage{config.require_archive_reason ? " *" : " (optionnel)"}
            </span>
            <input
              type="text"
              required={config.require_archive_reason}
              placeholder="Ex : Doublon avec le programme existant / contrainte ITAR…"
              value={decisionComments[rejectTarget.id] ?? ""}
              onChange={(e) =>
                setDecisionComments((prev) => ({
                  ...prev,
                  [rejectTarget.id]: e.target.value,
                }))
              }
            />
          </label>
        ) : null}
      </ConfirmDialog>
    </div>
  );
}
