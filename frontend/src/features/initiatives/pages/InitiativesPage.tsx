import { useAuth } from "../../../app/providers/AuthProvider";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import { formatDate, visibilityLabel } from "../../../shared/services/formatters";
import type { InitiativeStatus } from "../../../shared/types/api";
import { InitiativeDetailPanel } from "../components/InitiativeDetailPanel";
import { InitiativeForm } from "../components/InitiativeForm";
import { SimilarityRadar } from "../components/SimilarityRadar";
import { useInitiatives } from "../hooks/useInitiatives";

const ALL_STATUSES: InitiativeStatus[] = [
  "idea",
  "pending_validation",
  "scoping",
  "in_progress",
  "deployed",
  "archived",
];

export function InitiativesPage() {
  const { user } = useAuth();
  const config = useRuntimeConfig();
  const vm = useInitiatives();

  if (!user) return null;

  return (
    <div className="stack">
      <header className="row-between">
        <div>
          <h1>Projets &amp; Idées</h1>
          <p className="muted">
            Cloisonnement ACL à 3 niveaux ({config.allowed_visibility_levels.join(", ")}),
            paternité horodatée et détection de doublons temps réel.
          </p>
        </div>
        <button
          type="button"
          className="primary"
          onClick={() => vm.setShowCreate((v) => !v)}
        >
          {vm.showCreate ? "Fermer le formulaire" : "+ Déposer une idée / un projet"}
        </button>
      </header>

      {vm.error ? <Alert tone="error">{vm.error}</Alert> : null}
      {vm.notice ? <Alert tone="ok">{vm.notice}</Alert> : null}

      {vm.showCreate ? (
        <div className="split-layout">
          <InitiativeForm
            allowedVisibilities={config.allowed_visibility_levels}
            managerValidationRequired={config.manager_validation_required}
            isManagerOrAdmin={user.is_manager_or_admin}
            userGroupIds={user.group_ids}
            departments={vm.departments}
            groups={vm.groups}
            skills={vm.skills}
            directory={vm.directory}
            title={vm.title}
            onTitleChange={vm.setTitle}
            publicSummary={vm.publicSummary}
            onPublicSummaryChange={vm.setPublicSummary}
            fullDescription={vm.fullDescription}
            onFullDescriptionChange={vm.setFullDescription}
            visibility={vm.visibility}
            onVisibilityChange={vm.setVisibility}
            selectedGroupIds={vm.selectedGroupIds}
            onSelectedGroupIdsChange={vm.setSelectedGroupIds}
            initialStatus={vm.initialStatus}
            onInitialStatusChange={vm.setInitialStatus}
            departmentId={vm.departmentId}
            onDepartmentIdChange={vm.setDepartmentId}
            selectedSkillIds={vm.selectedSkillIds}
            onSelectedSkillIdsChange={vm.setSelectedSkillIds}
            selectedMemberIds={vm.selectedMemberIds}
            onSelectedMemberIdsChange={vm.setSelectedMemberIds}
            onSubmit={() => void vm.createInitiative()}
            onCancel={() => vm.setShowCreate(false)}
          />
          <SimilarityRadar
            similarity={vm.similarity}
            loading={vm.simLoading}
            duplicateThreshold={config.duplicate_threshold}
            synergyThreshold={config.synergy_threshold}
            onInspect={(id) => void vm.openDetail(id)}
          />
        </div>
      ) : null}

      {vm.selectedDetail ? (
        <InitiativeDetailPanel
          key={vm.selectedDetail.id}
          detail={vm.selectedDetail}
          allInitiatives={vm.items}
          canEdit={vm.selectedDetail.created_by === user.id || user.is_manager_or_admin}
          criticalFriendEnabled={config.critical_friend_enabled}
          criticalFriends={vm.criticalFriends}
          onClose={() => vm.setSelectedDetail(null)}
          onChangeStatus={(id, st, reason) => void vm.changeStatus(id, st, reason)}
          onMerge={(src, tgt, notes) => void vm.mergeInto(src, tgt, notes)}
          onLoadCriticalFriends={(id) => void vm.loadCriticalFriends(id)}
        />
      ) : null}

      {/* Filtres */}
      <section className="card grid-2" aria-label="Filtres du catalogue">
        <label className="field">
          <span>Recherche texte (respecte l&apos;ACL)</span>
          <input
            type="text"
            placeholder="Mot-clé, titre, résumé…"
            value={vm.searchFilter}
            onChange={(e) => vm.setSearchFilter(e.target.value)}
          />
        </label>
        <label className="field">
          <span>Statut</span>
          <select value={vm.statusFilter} onChange={(e) => vm.setStatusFilter(e.target.value)}>
            <option value="">Tous les statuts</option>
            {ALL_STATUSES.map((st) => (
              <option key={st} value={st}>
                {config.status_labels[st] ?? st}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Département</span>
          <select
            value={vm.departmentFilter}
            onChange={(e) => vm.setDepartmentFilter(e.target.value)}
          >
            <option value="">Tous les départements</option>
            {vm.departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Visibilité</span>
          <select
            value={vm.visibilityFilter}
            onChange={(e) => vm.setVisibilityFilter(e.target.value)}
          >
            <option value="">Toutes</option>
            {config.allowed_visibility_levels.map((v) => (
              <option key={v} value={v}>
                {visibilityLabel(v)}
              </option>
            ))}
          </select>
        </label>
      </section>

      {vm.loading ? (
        <p className="muted">Chargement du catalogue…</p>
      ) : vm.items.length === 0 ? (
        <p className="card-muted muted">
          Aucune initiative visible ne correspond à ces filtres.
        </p>
      ) : (
        <div className="stack">
          <small className="muted">{vm.items.length} initiative(s) accessible(s)</small>
          {vm.items.map((it) => (
            <article key={it.id} className="card stack">
              <div className="row-between">
                <h3>{it.title}</h3>
                <div className="row">
                  <Badge
                    tone={
                      it.status === "archived"
                        ? "danger"
                        : it.status === "pending_validation"
                          ? "warn"
                          : it.status === "deployed"
                            ? "ok"
                            : "info"
                    }
                  >
                    {it.status_label}
                  </Badge>
                  <Badge
                    tone={
                      it.visibility === "restricted"
                        ? "danger"
                        : it.visibility === "summary_only"
                          ? "warn"
                          : "neutral"
                    }
                  >
                    {visibilityLabel(it.visibility)}
                  </Badge>
                </div>
              </div>
              <p style={{ marginBottom: 0 }}>{it.public_summary}</p>
              {it.is_summary_redacted ? (
                <small className="muted">
                  Description détaillée masquée (habilitation requise).
                </small>
              ) : null}
              {it.archive_reason ? (
                <small style={{ color: "var(--color-danger-text)" }}>
                  Motif d&apos;archivage : {it.archive_reason}
                </small>
              ) : null}
              <div className="row-between">
                <small className="muted">
                  {it.department_name} · Initiateur : <strong>{it.created_by_name}</strong> (
                  {formatDate(it.created_at)})
                  {it.co_initiators.length > 0
                    ? ` · Co-initiateurs : ${it.co_initiators.join(", ")}`
                    : ""}
                </small>
                <button type="button" onClick={() => void vm.openDetail(it.id)}>
                  Ouvrir la fiche
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
