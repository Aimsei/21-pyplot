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
  return (
    <form
      className="card stack"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit();
      }}
    >
      <h2>Déposer une idée ou un projet</h2>
      <small className="muted">
        Votre paternité est horodatée de façon inaltérable dès la soumission.{" "}
        {managerValidationRequired && !isManagerOrAdmin
          ? "Selon la configuration runtime active, l'idée passera en file de validation manager."
          : "Publication directe activée."}
      </small>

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
        <span>Description détaillée (optionnelle — masquée hors groupes si Résumé seul / Restreint)</span>
        <textarea
          rows={4}
          value={fullDescription}
          onChange={(e) => onFullDescriptionChange(e.target.value)}
          placeholder="Détails techniques, contexte, contraintes…"
        />
      </label>

      <div className="grid-2">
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
      </div>

      {visibility !== "public" ? (
        <fieldset>
          <legend>Groupes d&apos;habilitation autorisés * (obligatoire)</legend>
          <div className="row">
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

      <details>
        <summary>Compétences associées ({selectedSkillIds.length} sélectionnée(s))</summary>
        <div className="row" style={{ marginTop: "0.5rem" }}>
          {skills.map((sk) => (
            <label key={sk.id} className="inline-check">
              <input
                type="checkbox"
                checked={selectedSkillIds.includes(sk.id)}
                onChange={() => onSelectedSkillIdsChange(toggleId(selectedSkillIds, sk.id))}
              />
              <span>{sk.name}</span>
            </label>
          ))}
        </div>
      </details>

      <details>
        <summary>Collaborateurs impliqués ({selectedMemberIds.length} sélectionné(s))</summary>
        <div className="row" style={{ marginTop: "0.5rem" }}>
          {directory.map((u) => (
            <label key={u.id} className="inline-check">
              <input
                type="checkbox"
                checked={selectedMemberIds.includes(u.id)}
                onChange={() => onSelectedMemberIdsChange(toggleId(selectedMemberIds, u.id))}
              />
              <span>
                {u.full_name} ({u.department_name})
              </span>
            </label>
          ))}
        </div>
      </details>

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
