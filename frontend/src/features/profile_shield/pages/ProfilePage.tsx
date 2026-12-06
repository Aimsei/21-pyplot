import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import {
  addDaysDateInput,
  formatDate,
  roleLabel,
} from "../../../shared/services/formatters";
import type { AvailabilityStatus } from "../../../shared/types/api";
import { useProfile } from "../hooks/useProfile";

export function ProfilePage() {
  const vm = useProfile();

  if (vm.loading) return <p className="muted">Chargement de votre profil…</p>;
  if (!vm.profile) {
    return <Alert tone="error">{vm.error ?? "Impossible de charger votre profil."}</Alert>;
  }

  const p = vm.profile;
  const maxFocusDate = addDaysDateInput(p.max_focus_days_for_role);
  const isFocusInCooldown =
    Boolean(p.focus_cooldown_until) &&
    new Date(p.focus_cooldown_until ?? 0).getTime() > Date.now() &&
    p.availability_status !== "focus";
  const pendingSkills = p.skills.filter((s) => !s.is_validated_by_user && !s.is_hidden_by_user);
  const activeSkills = p.skills.filter((s) => s.is_validated_by_user && !s.is_hidden_by_user);
  const hiddenSkills = p.skills.filter((s) => s.is_hidden_by_user);

  return (
    <div className="stack">
      <header>
        <h1>Mon profil &amp; Bouclier de sollicitation</h1>
        <p className="muted">
          {p.full_name} · {roleLabel(p.role)} (niv. {p.hierarchy_level}) ·{" "}
          {p.job_title ?? "Poste non renseigné"} · {p.department_name}
        </p>
        <div className="row">
          {p.shield.badges.map((b) => (
            <Badge key={b} tone={b.includes("Très sollicité") ? "warn" : "info"}>
              {b}
            </Badge>
          ))}
          <small className="muted">
            Charge 7 jours glissants : <strong>{p.shield.load_7d}</strong> /{" "}
            {p.weekly_quota_max} (facteur lissage actuel : ×{p.shield.combined_multiplier.toFixed(2)})
          </small>
          {p.departure_date ? (
            <Badge tone="warn">Départ prévu le {formatDate(p.departure_date)}</Badge>
          ) : null}
        </div>
      </header>

      {vm.error ? <Alert tone="error">{vm.error}</Alert> : null}
      {vm.notice ? <Alert tone="ok">{vm.notice}</Alert> : null}

      <form
        className="card stack"
        onSubmit={(e) => {
          e.preventDefault();
          void vm.saveAvailability();
        }}
      >
        <h2>Disponibilité, mode Focus &amp; volontariat</h2>
        {isFocusInCooldown && p.focus_cooldown_until ? (
          <Alert tone="warn">
            Mode Focus en période de carence ({p.focus_cooldown_days} jours entre deux activations
            selon runtime.yaml). Prochaine activation possible le{" "}
            <strong>{formatDate(p.focus_cooldown_until)}</strong>.
          </Alert>
        ) : null}
        <div className="grid-2">
          <label className="field">
            <span>Statut de disponibilité</span>
            <select
              value={vm.availability}
              onChange={(e) => vm.setAvailability(e.target.value as AvailabilityStatus)}
            >
              <option value="open">Disponible (open)</option>
              <option value="urgent_only">Urgences uniquement (urgent_only)</option>
              <option value="focus" disabled={isFocusInCooldown}>
                Mode Focus temporaire (focus)
                {isFocusInCooldown ? " — carence en cours" : ""}
              </option>
            </select>
            {p.focus_cooldown_days > 0 ? (
              <small className="muted">
                Délai de carence configuré ({p.focus_cooldown_days} j entre deux périodes Focus).
              </small>
            ) : null}
          </label>

          {vm.availability === "focus" ? (
            <label className="field">
              <span>
                Fin du mode Focus (max {p.max_focus_days_for_role} jours selon runtime.yaml)
              </span>
              <input
                type="date"
                required
                min={addDaysDateInput(1)}
                max={maxFocusDate}
                value={vm.focusUntilDate}
                onChange={(e) => vm.setFocusUntilDate(e.target.value)}
              />
            </label>
          ) : null}

          <label className="field">
            <span>Quota hebdomadaire avant lissage ({vm.weeklyQuota} sollicitations / 7j)</span>
            <input
              type="number"
              min={1}
              max={50}
              value={vm.weeklyQuota}
              onChange={(e) => vm.setWeeklyQuota(Number(e.target.value))}
            />
          </label>
        </div>

        <label className="inline-check">
          <input
            type="checkbox"
            checked={vm.isVolunteer}
            onChange={(e) => vm.setIsVolunteer(e.target.checked)}
          />
          <span>
            Je suis volontaire pour le mode <strong>« Esprit critique »</strong> (challenger des
            idées d&apos;autres départements avant lancement)
          </span>
        </label>

        <div>
          <button type="submit" className="primary">
            Enregistrer mes préférences
          </button>
        </div>
      </form>

      {/* Compétences inférées en attente de validation 1-clic */}
      <section className="card stack">
        <h2>Compétences en attente de validation ({pendingSkills.length})</h2>
        <small className="muted">
          Tant qu&apos;une compétence inférée par un connecteur n&apos;est pas validée, elle
          n&apos;apparaît pas dans le moteur de recherche.
        </small>
        {pendingSkills.length === 0 ? (
          <p className="muted">Aucune compétence en attente.</p>
        ) : (
          pendingSkills.map((s) => (
            <div key={s.skill_id} className="card-muted row-between">
              <div>
                <strong>{s.skill_name}</strong> ({s.category}) · source{" "}
                <span className="mono">{s.source}</span> · niveau {s.proficiency_level}/5
              </div>
              <div className="row">
                <button
                  type="button"
                  className="primary"
                  onClick={() => void vm.toggleValidateSkill(s.skill_id, true)}
                >
                  Valider en 1 clic
                </button>
                <button
                  type="button"
                  className="danger"
                  onClick={() => void vm.toggleHideSkill(s.skill_id, true)}
                >
                  Masquer
                </button>
              </div>
            </div>
          ))
        )}
      </section>

      {/* Compétences validées & actives */}
      <section className="card stack">
        <h2>Compétences validées et visibles ({activeSkills.length})</h2>
        <small className="muted">
          Découplées des projets classifiés : une compétence validée vous permet de remonter sans
          jamais exposer le nom d&apos;un projet restreint.
        </small>
        {activeSkills.length === 0 ? (
          <p className="muted">Aucune compétence validée.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Compétence</th>
                  <th>Acronymes / synonymes</th>
                  <th>Niveau</th>
                  <th>Source</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {activeSkills.map((s) => (
                  <tr key={s.skill_id}>
                    <td>
                      <strong>{s.skill_name}</strong>
                      <br />
                      <small className="muted">{s.category}</small>
                    </td>
                    <td className="mono">{s.synonyms.join(", ") || "—"}</td>
                    <td>{s.proficiency_level}/5</td>
                    <td className="mono">{s.source}</td>
                    <td>
                      <button
                        type="button"
                        onClick={() => void vm.toggleHideSkill(s.skill_id, true)}
                      >
                        Masquer (ne plus être sollicité)
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <form
          className="card-muted row"
          onSubmit={(e) => {
            e.preventDefault();
            void vm.addSkill();
          }}
        >
          <select
            aria-label="Ajouter une compétence"
            value={vm.newSkillId}
            onChange={(e) => vm.setNewSkillId(e.target.value)}
            style={{ flex: "1 1 260px" }}
            required
          >
            <option value="">Ajouter une compétence du référentiel…</option>
            {vm.availableToAdd.map((sk) => (
              <option key={sk.id} value={sk.id}>
                {sk.name} ({sk.category})
              </option>
            ))}
          </select>
          <select
            aria-label="Niveau de maîtrise"
            value={vm.newSkillLevel}
            onChange={(e) => vm.setNewSkillLevel(Number(e.target.value))}
            style={{ width: "auto" }}
          >
            {[1, 2, 3, 4, 5].map((n) => (
              <option key={n} value={n}>
                Niveau {n}/5
              </option>
            ))}
          </select>
          <button type="submit">Ajouter</button>
        </form>
      </section>

      {/* Compétences masquées (droit à l'oubli métier) */}
      <section className="card stack">
        <h2>Compétences masquées ({hiddenSkills.length})</h2>
        {hiddenSkills.length === 0 ? (
          <p className="muted">Aucune compétence masquée.</p>
        ) : (
          hiddenSkills.map((s) => (
            <div key={s.skill_id} className="card-muted row-between">
              <span>
                {s.skill_name} <Badge>Exclue du matching</Badge>
              </span>
              <button type="button" onClick={() => void vm.toggleHideSkill(s.skill_id, false)}>
                Réactiver
              </button>
            </div>
          ))
        )}
      </section>
    </div>
  );
}
