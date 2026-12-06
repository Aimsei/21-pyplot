import { useMemo } from "react";
import { ComboboxMulti } from "../../../shared/components/ComboboxMulti";
import { visibilityLabel } from "../../../shared/services/formatters";
import type {
  Department,
  SecurityGroup,
  Skill,
  UserDirectoryItem,
  VisibilityLevel,
} from "../../../shared/types/api";

interface InitiativeFormProps {
  allowedVisibilities: VisibilityLevel[];
  managerValidationRequired: boolean;
  isManagerOrAdmin: boolean;
  userGroupIds: string[];
  departments: Department[];
  groups: SecurityGroup[];
  skills: Skill[];
  directory: UserDirectoryItem[];
  title: string;
  onTitleChange: (v: string) => void;
  publicSummary: string;
  onPublicSummaryChange: (v: string) => void;
  fullDescription: string;
  onFullDescriptionChange: (v: string) => void;
  visibility: VisibilityLevel;
  onVisibilityChange: (v: VisibilityLevel) => void;
  selectedGroupIds: string[];
  onSelectedGroupIdsChange: (ids: string[]) => void;
  initialStatus: "idea" | "scoping" | "in_progress" | "deployed";
  onInitialStatusChange: (s: "idea" | "scoping" | "in_progress" | "deployed") => void;
  departmentId: string;
  onDepartmentIdChange: (v: string) => void;
  selectedSkillIds: string[];
  onSelectedSkillIdsChange: (ids: string[]) => void;
  selectedMemberIds: string[];
  onSelectedMemberIdsChange: (ids: string[]) => void;
  onSubmit: () => void;
  onCancel: () => void;
}

function toggleId(list: string[], id: string): string[] {
  return list.includes(id) ? list.filter((x) => x !== id) : [...list, id];
}

export function InitiativeForm({
  allowedVisibilities,
  managerValidationRequired,
  isManagerOrAdmin,
  userGroupIds,
  departments,
  groups,
  skills,
  directory,
  title,
  onTitleChange,
  publicSummary,
  onPublicSummaryChange,
  fullDescription,
  onFullDescriptionChange,
  visibility,
  onVisibilityChange,
  selectedGroupIds,
  onSelectedGroupIdsChange,
  initialStatus,
  onInitialStatusChange,
  departmentId,
  onDepartmentIdChange,
  selectedSkillIds,
  onSelectedSkillIdsChange,
  selectedMemberIds,
  onSelectedMemberIdsChange,
  onSubmit,
  onCancel,
}: InitiativeFormProps) {
  const skillOptions = useMemo(
    () =>
      skills.map((sk) => ({
        id: sk.id,
        label: sk.name,
        meta: sk.category,
        keywords: sk.synonyms.join(" "),
      })),
    [skills],
  );

  const memberOptions = useMemo(
    () =>
      directory.map((u) => ({
        id: u.id,
        label: u.full_name,
        meta: u.department_name,
        keywords: `${u.email} ${u.job_title ?? ""}`,
      })),
    [directory],
  );

  return (
    <form
      className="card stack"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit();
      }}
    >
      <div className="stack-xs">
        <h2>Déposer une idée ou un projet</h2>
        <small className="muted">
          Paternité horodatée de façon inaltérable dès la soumission.{" "}
          {managerValidationRequired && !isManagerOrAdmin
            ? "Selon la configuration runtime, l'idée passera en file de validation manager."
            : "Publication directe activée."}
        </small>
      </div>

      {/* Bloc 1 : L'essentiel */}
      <div className="form-section">
        <span className="form-section-title">1. L&apos;essentiel</span>
        <label className="field">
          <span>Titre *</span>
          <input
            type="text"
            required
            minLength={4}
            value={title}
            onChange={(e) => onTitleChange(e.target.value)}
            placeholder="Ex : Générateur SBOM CycloneDX offline pour images Docker"
          />
        </label>

        <label className="field">
          <span>Résumé public neutre * (indexé publiquement sauf si Restreint)</span>
          <textarea
            required
            minLength={10}
            value={publicSummary}
            onChange={(e) => onPublicSummaryChange(e.target.value)}
            placeholder="Décrivez l'objectif en quelques phrases sans information classifiée si mode Résumé seul."
          />
        </label>

        <label className="field">
          <span>
            Description détaillée (optionnelle — masquée hors groupes si Résumé seul / Restreint)
          </span>
          <textarea
            rows={4}
            value={fullDescription}
            onChange={(e) => onFullDescriptionChange(e.target.value)}
            placeholder="Détails techniques, contexte, contraintes…"
          />
        </label>
      </div>

      {/* Bloc 2 : Confidentialité & ACL */}
      <div className="form-section">
        <span className="form-section-title">2. Confidentialité &amp; gouvernance ACL</span>
        <div className="grid-2">
          <label className="field">
            <span>Niveau de confidentialité (ACL)</span>
            <select
              value={visibility}
              onChange={(e) => onVisibilityChange(e.target.value as VisibilityLevel)}
            >
              {allowedVisibilities.map((v) => (
                <option key={v} value={v}>
                  {visibilityLabel(v)}
                </option>
              ))}
            </select>
          </label>

          <label className="field">
            <span>Département porteur</span>
            <select value={departmentId} onChange={(e) => onDepartmentIdChange(e.target.value)}>
              <option value="">Mon département</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </label>

          <label className="field">
            <span>Statut initial</span>
            <select
              value={initialStatus}
              onChange={(e) =>
                onInitialStatusChange(
                  e.target.value as "idea" | "scoping" | "in_progress" | "deployed",
                )
              }
            >
              <option value="idea">Idée</option>
              {isManagerOrAdmin ? (
                <>
                  <option value="scoping">En cadrage</option>
                  <option value="in_progress">En cours</option>
                  <option value="deployed">Déployé</option>
                </>
              ) : null}
            </select>
          </label>
        </div>

        {visibility !== "public" ? (
          <fieldset>
            <legend>Groupes d&apos;habilitation autorisés * (obligatoire)</legend>
            <div className="row-md mt-1">
              {groups.map((g) => {
                const memberOf = userGroupIds.includes(g.id);
                return (
                  <label key={g.id} className="inline-check">
                    <input
                      type="checkbox"
                      checked={selectedGroupIds.includes(g.id)}
                      onChange={() => onSelectedGroupIdsChange(toggleId(selectedGroupIds, g.id))}
                    />
                    <span>
                      <span className="mono">{g.code}</span> — {g.name}
                      {memberOf ? " (habilité)" : ""}
                    </span>
                  </label>
                );
              })}
            </div>
          </fieldset>
        ) : null}
      </div>

      {/* Bloc 3 : Équipe & compétences (combobox filtrables avec puces) */}
      <div className="form-section">
        <span className="form-section-title">3. Équipe &amp; compétences</span>
        <ComboboxMulti
          label="Compétences associées"
          placeholder="Rechercher une compétence ou un acronyme (ex. PKI, SBOM, DO-178C)…"
          options={skillOptions}
          selectedIds={selectedSkillIds}
          onChange={onSelectedSkillIdsChange}
          emptyText="Aucune compétence correspondante."
        />
        <ComboboxMulti
          label="Collaborateurs impliqués"
          placeholder="Rechercher par nom, département ou poste…"
          options={memberOptions}
          selectedIds={selectedMemberIds}
          onChange={onSelectedMemberIdsChange}
          emptyText="Aucun collaborateur correspondant."
        />
      </div>

      <div className="row">
        <button type="submit" className="primary">
          Enregistrer l&apos;initiative
        </button>
        <button type="button" onClick={onCancel}>
          Annuler
        </button>
      </div>
    </form>
  );
}
