import { useEffect } from "react";
import { Alert } from "../../../shared/components/Alert";
import { AvatarHex } from "../../../shared/components/AvatarHex";
import { Badge } from "../../../shared/components/Badge";
import { Icon } from "../../../shared/components/Icon";
import { SkeletonList } from "../../../shared/components/Skeleton";
import { useToast } from "../../../shared/components/ToastProvider";
import {
  addDaysDateInput,
  formatDate,
  roleLabel,
} from "../../../shared/services/formatters";
import type { AvailabilityStatus } from "../../../shared/types/api";
import { useProfile } from "../hooks/useProfile";

function LevelDots({ level }: { level: number }) {
  return (
    <span className="level-dots" role="img" aria-label={`Niveau ${level} sur 5`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <span
          key={n}
          className={`level-dot ${n <= level ? "level-dot-filled" : ""}`.trim()}
          aria-hidden="true"
        />
      ))}
    </span>
  );
}

export function ProfilePage() {
  const vm = useProfile();
  const toast = useToast();

  useEffect(() => {
    if (vm.notice) {
      toast.push(vm.notice, "ok");
    }
  }, [vm.notice, toast]);

  if (vm.loading) return <SkeletonList count={3} label="Chargement de votre profil…" />;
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

  const segmentTotal = Math.max(1, Math.min(12, p.weekly_quota_max));
  const filledSegments = Math.min(
    segmentTotal,
    Math.round((p.shield.load_7d / Math.max(1, p.weekly_quota_max)) * segmentTotal),
  );
  const visibilityPercent = Math.round(p.shield.combined_multiplier * 100);

  const quickFocusPresets = Array.from(
    new Set(
      [2, p.default_focus_days, p.max_focus_days_for_role].filter(
        (d) => d >= 1 && d <= p.max_focus_days_for_role,
      ),
    ),
  ).sort((a, b) => a - b);

  const availabilityOptions: {
    value: AvailabilityStatus;
    title: string;
    description: string;
    dotClass: string;
    disabled?: boolean;
  }[] = [
    {
      value: "open",
      title: "Disponible",
      description: "Recommandations normales selon vos compétences validées et votre charge.",
      dotClass: "status-dot-open",
    },
    {
      value: "urgent_only",
      title: "Urgences uniquement",
      description: "Priorité fortement réduite sur les requêtes standard, joignable si urgence.",
      dotClass: "status-dot-urgent_only",
    },
    {
      value: "focus",
      title: "Mode Focus",
      description: isFocusInCooldown
        ? `Carence active jusqu'au ${formatDate(p.focus_cooldown_until)}.`
        : `Indisponible temporairement (max ${p.max_focus_days_for_role} j, retour auto à échéance).`,
      dotClass: "status-dot-focus",
      disabled: isFocusInCooldown,
    },
  ];

  return (
    <div className="stack">
      <header className="page-header">
        <div className="row-md">
          <AvatarHex name={p.full_name} size="lg" />
          <div className="stack-xs">
            <h1>Mon profil &amp; Bouclier</h1>
            <p className="page-subtitle">
              Votre bouclier anti-sur-sollicitation — vous contrôlez 100 % des sujets sur lesquels
              vous êtes sollicité.
            </p>
            <small className="muted">
              {p.full_name} · {roleLabel(p.role)} (niv. {p.hierarchy_level}) ·{" "}
              {p.job_title ?? "Poste non renseigné"} · {p.department_name}
            </small>
          </div>
        </div>
        <div className="row">
          {p.shield.badges.map((b) => (
            <Badge
              key={b}
              tone={b.includes("Très sollicité") ? "amber" : b === "Disponible" ? "ok" : "info"}
            >
              {b}
            </Badge>
          ))}
          {p.departure_date ? (
            <Badge tone="warn">Départ prévu le {formatDate(p.departure_date)}</Badge>
          ) : null}
        </div>
      </header>

      {vm.error ? <Alert tone="error">{vm.error}</Alert> : null}

      {/* Section « À valider en 1 clic » mise en avant en haut si des compétences attendent */}
      {pendingSkills.length > 0 ? (
        <section className="card-amber stack-sm" aria-labelledby="pending-skills-heading">
          <div className="row-between">
            <h2 id="pending-skills-heading">
              À valider en 1 clic ({pendingSkills.length})
            </h2>
            <Badge tone="amber">Invisibles tant que non validées</Badge>
          </div>
          <small className="text-secondary">
            Ces compétences ont été suggérées par les connecteurs internes. Tant que vous ne les
            validez pas, elles ne sont pas utilisées par le moteur de recherche.
          </small>
          <div className="stack-sm">
            {pendingSkills.map((s) => (
              <div key={s.skill_id} className="card card-compact row-between">
                <div className="stack-xs">
                  <strong>{s.skill_name}</strong>
                  <small className="muted">
                    {s.category} · source <span className="mono">{s.source}</span> · niveau{" "}
                    {s.proficiency_level}/5
                  </small>
                </div>
                <div className="row">
                  <button
                    type="button"
                    className="ok btn-sm"
                    onClick={() => void vm.toggleValidateSkill(s.skill_id, true)}
                  >
                    <Icon name="check" size={14} />
                    <span>Valider</span>
                  </button>
                  <button
                    type="button"
                    className="btn-sm"
                    onClick={() => void vm.toggleHideSkill(s.skill_id, true)}
                  >
                    <Icon name="x" size={14} />
                    <span>Masquer</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {/* Jauge de charge 7 jours glissants */}
      <section className="card stack-sm" aria-label="État actuel de votre bouclier">
        <div className="row-between">
          <h2>Charge reçue sur 7 jours glissants</h2>
          <span className="mono">
            <strong>{p.shield.load_7d}</strong> / {p.weekly_quota_max} sollicitations
          </span>
        </div>
        <div
          className="load-segments"
          role="img"
          aria-label={`Charge ${p.shield.load_7d} sur ${p.weekly_quota_max} sollicitations cette semaine`}
        >
          {Array.from({ length: segmentTotal }, (_, idx) => (
            <span
              key={idx}
              className={`load-segment ${
                idx < filledSegments
                  ? p.shield.is_heavily_solicited
                    ? "load-segment-warn"
                    : "load-segment-ok"
                  : ""
              }`.trim()}
            />
          ))}
        </div>
        <small className="text-secondary">
          {visibilityPercent >= 99
            ? "Votre visibilité dans les recommandations est actuellement à 100 %."
            : `Votre visibilité est temporairement réduite à ${visibilityPercent} % pour protéger votre temps (lissage ×${p.shield.combined_multiplier.toFixed(2)}).`}
        </small>
      </section>

      {/* Disponibilité (3 cartes radio cliquables) & quota */}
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
            selon <code>runtime.yaml</code>). Prochaine activation possible le{" "}
            <strong>{formatDate(p.focus_cooldown_until)}</strong>.
          </Alert>
        ) : null}

        <div className="radio-cards" role="radiogroup" aria-label="Statut de disponibilité">
          {availabilityOptions.map((opt) => {
            const active = vm.availability === opt.value;
            return (
              <label
                key={opt.value}
                className={`radio-card ${active ? "radio-card-active" : ""} ${
                  opt.disabled ? "radio-card-disabled" : ""
                }`.trim()}
              >
                <input
                  type="radio"
                  name="availability"
                  className="radio-card-input"
                  value={opt.value}
                  checked={active}
                  disabled={opt.disabled}
                  onChange={() => vm.setAvailability(opt.value)}
                />
                <span className="row">
                  <span className={`status-dot ${opt.dotClass}`} aria-hidden="true" />
                  <strong>{opt.title}</strong>
                </span>
                <small className="text-secondary">{opt.description}</small>
              </label>
            );
          })}
        </div>

        {vm.availability === "focus" ? (
          <div className="card-muted stack-sm">
            <div className="row-between">
              <small>
                <strong>Durée rapide du mode Focus</strong> (plafond rôle :{" "}
                {p.max_focus_days_for_role} j)
              </small>
              <div className="row">
                {quickFocusPresets.map((days) => (
                  <button
                    key={days}
                    type="button"
                    className="btn-sm"
                    onClick={() => vm.setFocusUntilDate(addDaysDateInput(days))}
                  >
                    {days} j{days === p.default_focus_days ? " (défaut)" : ""}
                    {days === p.max_focus_days_for_role && days !== p.default_focus_days
                      ? " (max)"
                      : ""}
                  </button>
                ))}
              </div>
            </div>
            <label className="field">
              <span>Date de fin du mode Focus (fin de journée UTC incluse)</span>
              <input
                type="date"
                required
                min={addDaysDateInput(1)}
                max={maxFocusDate}
                value={vm.focusUntilDate}
                onChange={(e) => vm.setFocusUntilDate(e.target.value)}
              />
            </label>
          </div>
        ) : null}

        <div className="grid-2">
          <label className="field">
            <span>Quota hebdomadaire avant lissage ({vm.weeklyQuota} sollicitations / 7 j)</span>
            <input
              type="number"
              min={1}
              max={50}
              value={vm.weeklyQuota}
              onChange={(e) => vm.setWeeklyQuota(Number(e.target.value))}
            />
          </label>
          {p.focus_cooldown_days > 0 ? (
            <div className="card-muted row">
              <Icon name="clock" size={16} className="muted" />
              <small className="muted">
                Délai de carence Focus configuré : <strong>{p.focus_cooldown_days} jours</strong>{" "}
                entre deux périodes.
              </small>
            </div>
          ) : null}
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

      {/* Compétences validées & actives (puces/cartes avec niveau visuel 5 points) */}
      <section className="card stack">
        <div className="row-between">
          <div className="stack-xs">
            <h2>Compétences validées ({activeSkills.length})</h2>
            <small className="muted">
              Découplées de vos projets classifiés : vous remontez sur le savoir-faire sans jamais
              exposer un projet restreint.
            </small>
          </div>
        </div>

        {activeSkills.length === 0 ? (
          <p className="muted">Aucune compétence validée.</p>
        ) : (
          <div className="skill-cards-grid">
            {activeSkills.map((s) => (
              <div key={s.skill_id} className="skill-card">
                <div className="stack-xs">
                  <div className="row-between-top">
                    <strong>{s.skill_name}</strong>
                    <LevelDots level={s.proficiency_level} />
                  </div>
                  <small className="muted">
                    {s.category} · <span className="mono">{s.source}</span>
                  </small>
                  {s.synonyms.length > 0 ? (
                    <small className="mono muted">{s.synonyms.join(", ")}</small>
                  ) : null}
                </div>
                <div className="row-between">
                  <small className="muted">Visible</small>
                  <button
                    type="button"
                    className="btn-sm ghost"
                    onClick={() => void vm.toggleHideSkill(s.skill_id, true)}
                  >
                    Masquer
                  </button>
                </div>
              </div>
            ))}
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
            className="grow"
            value={vm.newSkillId}
            onChange={(e) => vm.setNewSkillId(e.target.value)}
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
            className="w-auto"
            value={vm.newSkillLevel}
            onChange={(e) => vm.setNewSkillLevel(Number(e.target.value))}
          >
            {[1, 2, 3, 4, 5].map((n) => (
              <option key={n} value={n}>
                Niveau {n}/5
              </option>
            ))}
          </select>
          <button type="submit" className="primary btn-sm">
            <Icon name="plus" size={14} />
            <span>Ajouter</span>
          </button>
        </form>
      </section>

      {/* Compétences masquées repliées par défaut dans un accordéon */}
      <section className="card card-compact">
        <details>
          <summary>
            {hiddenSkills.length} compétence{hiddenSkills.length > 1 ? "s" : ""} masquée
            {hiddenSkills.length > 1 ? "s" : ""} (exclue{hiddenSkills.length > 1 ? "s" : ""} des
            recherches — droit à l&apos;oubli métier)
          </summary>
          <div className="stack-sm mt-3">
            {hiddenSkills.length === 0 ? (
              <p className="muted mb-0">Aucune compétence masquée.</p>
            ) : (
              hiddenSkills.map((s) => (
                <div key={s.skill_id} className="card-muted row-between">
                  <span className="row">
                    <span>{s.skill_name}</span>
                    <Badge>Exclue du matching</Badge>
                  </span>
                  <button
                    type="button"
                    className="btn-sm"
                    onClick={() => void vm.toggleHideSkill(s.skill_id, false)}
                  >
                    Réactiver
                  </button>
                </div>
              ))
            )}
          </div>
        </details>
      </section>
    </div>
  );
}
