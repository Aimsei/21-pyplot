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
  const { push } = useToast();

  useEffect(() => {
    if (vm.notice) {
      push(vm.notice, "ok");
    }
  }, [vm.notice, push]);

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
  const isProtected = p.shield.combined_multiplier < 0.99;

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
      description: "Vous pouvez recevoir des demandes sur vos sujets.",
      dotClass: "status-dot-open",
    },
    {
      value: "urgent_only",
      title: "Urgences seulement",
      description: "Vous n'êtes proposé qu'en cas de besoin urgent.",
      dotClass: "status-dot-urgent_only",
    },
    {
      value: "focus",
      title: "Mode Focus",
      description: isFocusInCooldown
        ? `Disponible à nouveau dès le ${formatDate(p.focus_cooldown_until)}.`
        : `Pause temporaire (jusqu'à ${p.max_focus_days_for_role} jours), avec retour automatique.`,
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
            <h1>Mon profil</h1>
            <p className="page-subtitle">
              Réglez votre disponibilité et choisissez les sujets sur lesquels vous souhaitez aider
              vos collègues.
            </p>
            <small className="muted">
              {p.full_name} · {roleLabel(p.role)}
              {p.job_title ? ` · ${p.job_title}` : ""} · {p.department_name}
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

      {/* Compétences proposées en attente de confirmation */}
      {pendingSkills.length > 0 ? (
        <section className="card-amber stack-sm" aria-labelledby="pending-skills-heading">
          <div className="row-between">
            <h2 id="pending-skills-heading">
              Compétences proposées à confirmer ({pendingSkills.length})
            </h2>
            <Badge tone="amber">Invisibles tant que non confirmées</Badge>
          </div>
          <small className="text-secondary">
            Ces sujets vous sont proposés à partir de votre activité. Ils ne seront visibles par vos
            collègues que si vous les validez.
          </small>
          <div className="stack-sm">
            {pendingSkills.map((s) => (
              <div key={s.skill_id} className="card card-compact row-between">
                <div className="stack-xs">
                  <strong>{s.skill_name}</strong>
                  <small className="muted">
                    {s.category} · Niveau {s.proficiency_level}/5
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

      {/* Activité de la semaine */}
      <section className="card stack-sm" aria-label="Demandes reçues cette semaine">
        <div className="row-between">
          <h2>Demandes reçues cette semaine</h2>
          <span className="mono">
            <strong>{p.shield.load_7d}</strong> sur {p.weekly_quota_max}
          </span>
        </div>
        <div
          className="load-segments"
          role="img"
          aria-label={`${p.shield.load_7d} demandes reçues sur ${p.weekly_quota_max} cette semaine`}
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
          {isProtected
            ? "Pour préserver votre temps, vous êtes moins souvent proposé cette semaine."
            : "Tout va bien : vous êtes proposé normalement aux collègues qui cherchent votre aide."}
        </small>
      </section>

      {/* Disponibilité & préférences */}
      <form
        className="card stack"
        onSubmit={(e) => {
          e.preventDefault();
          void vm.saveAvailability();
        }}
      >
        <h2>Disponibilité</h2>

        {isFocusInCooldown && p.focus_cooldown_until ? (
          <Alert tone="warn">
            Vous venez de terminer un mode Focus. Vous pourrez le réactiver à partir du{" "}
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
                <strong>Durée rapide</strong> (max {p.max_focus_days_for_role} jours)
              </small>
              <div className="row">
                {quickFocusPresets.map((days) => (
                  <button
                    key={days}
                    type="button"
                    className="btn-sm"
                    onClick={() => vm.setFocusUntilDate(addDaysDateInput(days))}
                  >
                    {days} j{days === p.default_focus_days ? " (recommandé)" : ""}
                    {days === p.max_focus_days_for_role && days !== p.default_focus_days
                      ? " (max)"
                      : ""}
                  </button>
                ))}
              </div>
            </div>
            <label className="field">
              <span>Date de fin du mode Focus</span>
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
            <span>Nombre maximum de demandes par semaine ({vm.weeklyQuota})</span>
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
                Un délai de <strong>{p.focus_cooldown_days} jours</strong> est prévu entre deux
                modes Focus.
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
            J&apos;accepte de donner un regard extérieur sur les projets d&apos;autres équipes
          </span>
        </label>

        <div>
          <button type="submit" className="primary">
            Enregistrer mes préférences
          </button>
        </div>
      </form>

      {/* Mes compétences */}
      <section className="card stack">
        <div className="stack-xs">
          <h2>Mes compétences ({activeSkills.length})</h2>
          <small className="muted">
            Vos compétences restent séparées des projets confidentiels : vous pouvez être sollicité
            sur un savoir-faire sans jamais exposer un dossier sensible.
          </small>
        </div>

        {activeSkills.length === 0 ? (
          <p className="muted">Aucune compétence enregistrée pour le moment.</p>
        ) : (
          <div className="skill-cards-grid">
            {activeSkills.map((s) => (
              <div key={s.skill_id} className="skill-card">
                <div className="stack-xs">
                  <div className="row-between-top">
                    <strong>{s.skill_name}</strong>
                    <LevelDots level={s.proficiency_level} />
                  </div>
                  <small className="muted">{s.category}</small>
                  {s.synonyms.length > 0 ? (
                    <small className="muted">{s.synonyms.join(", ")}</small>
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
            <option value="">Ajouter une compétence…</option>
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

      {/* Compétences masquées */}
      <section className="card card-compact">
        <details>
          <summary>
            {hiddenSkills.length} compétence{hiddenSkills.length > 1 ? "s" : ""} masquée
            {hiddenSkills.length > 1 ? "s" : ""} (non proposée{hiddenSkills.length > 1 ? "s" : ""}{" "}
            dans les recherches)
          </summary>
          <div className="stack-sm mt-3">
            {hiddenSkills.length === 0 ? (
              <p className="muted mb-0">Aucune compétence masquée.</p>
            ) : (
              hiddenSkills.map((s) => (
                <div key={s.skill_id} className="card-muted row-between">
                  <span className="row">
                    <span>{s.skill_name}</span>
                    <Badge>Masquée</Badge>
                  </span>
                  <button
                    type="button"
                    className="btn-sm"
                    onClick={() => void vm.toggleHideSkill(s.skill_id, false)}
                  >
                    Réafficher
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
