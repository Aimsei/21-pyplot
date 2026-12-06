import { AvatarHex } from "../../../shared/components/AvatarHex";
import { Badge, type BadgeTone } from "../../../shared/components/Badge";
import { ContactPanel } from "../../../shared/components/ContactPanel";
import { Icon, type IconName } from "../../../shared/components/Icon";
import { ScoreMeter } from "../../../shared/components/ScoreMeter";
import { formatPercent } from "../../../shared/services/formatters";
import type {
  ExpertRecommendation,
  MessagingChannel,
  PublicSourceWeights,
} from "../../../shared/types/api";
import { ScoreWaterfall } from "./ScoreWaterfall";

interface ExpertCardProps {
  expert: ExpertRecommendation;
  rank: number;
  /** Score du meilleur résultat (#1) pour qualifier la pertinence relative (optionnel). */
  topScore?: number;
  /** Nom d'un pair disponible alternatif affiché en douceur si l'expert est très sollicité. */
  alternativeExpertName?: string | null;
  /** Pondérations lues depuis `/api/v1/config/public` (zéro valeur codée en dur). */
  sourceWeights?: PublicSourceWeights;
  isContactOpen: boolean;
  isSolicitationSaved: boolean;
  /** Affiche le ContactPanel en mode inline si `false` (par défaut la modale parent gère le contact). */
  useInlineContact?: boolean;
  onRequestContact: (userId: string, channel?: MessagingChannel) => void;
  onToggleContact: () => void;
}

const DEFAULT_WEIGHTS: PublicSourceWeights = {
  initiatives: 0.5,
  skills: 0.35,
  job_description: 0.15,
};

function badgeToneForShield(label: string): BadgeTone {
  if (label.includes("Très sollicité")) return "amber";
  if (label.includes("Focus")) return "danger";
  if (label.includes("Urgences")) return "warn";
  if (label === "Disponible") return "ok";
  return "neutral";
}

function sourceLabel(src: string): string {
  switch (src) {
    case "initiative":
      return "Projet";
    case "skill":
      return "Compétence";
    case "job_description":
      return "Poste";
    case "rerouting":
      return "Rerouting";
    default:
      return src;
  }
}

function sourceIcon(src: string): IconName {
  switch (src) {
    case "initiative":
      return "folder";
    case "skill":
      return "award";
    case "job_description":
      return "briefcase";
    case "rerouting":
      return "reroute";
    default:
      return "sparkles";
  }
}

export function ExpertCard({
  expert,
  rank,
  topScore,
  alternativeExpertName,
  sourceWeights = DEFAULT_WEIGHTS,
  isContactOpen,
  isSolicitationSaved,
  useInlineContact = false,
  onRequestContact,
  onToggleContact,
}: ExpertCardProps) {
  const b = expert.breakdown;
  const wInit = Math.round(sourceWeights.initiatives * 100);
  const wSkills = Math.round(sourceWeights.skills * 100);
  const wJob = Math.round(sourceWeights.job_description * 100);

  // Détecte si le backend a renormalisé les poids en l'absence de projet visible
  const hasRenormalization =
    b.initiatives_score === 0 &&
    b.weighted_initiatives === 0 &&
    (b.weighted_skills > b.skills_score * sourceWeights.skills + 0.005 ||
      b.weighted_job_description > b.job_description_score * sourceWeights.job_description + 0.005);

  const isTop = rank === 1;

  return (
    <article
      className={`card stack card-interactive ${isTop ? "expert-card-top" : ""}`.trim()}
    >
      <div className="row-between-top">
        <div className="row-md">
          <AvatarHex name={expert.full_name} size="md" />
          <div className="stack-xs">
            <div className="row">
              {isTop ? (
                <span className="expert-rank-tag">#1 Recommandé</span>
              ) : (
                <span className="mono muted">#{rank}</span>
              )}
              <h3>{expert.full_name}</h3>
            </div>
            <small className="text-secondary">
              {expert.job_title ?? "Poste non renseigné"} · {expert.department_name} ·{" "}
              <span className="mono muted">{expert.email}</span>
            </small>
          </div>
        </div>

        <div className="row">
          <Badge tone="info">
            <ScoreMeter score={expert.score} topScore={topScore} />
          </Badge>
          {expert.shield.badges.map((lbl) => (
            <Badge
              key={lbl}
              tone={badgeToneForShield(lbl)}
              title={
                lbl.includes("Très sollicité")
                  ? "Son score est temporairement lissé pour répartir l'entraide. Vous pouvez quand même le contacter si besoin."
                  : undefined
              }
            >
              {lbl}
            </Badge>
          ))}
          {expert.is_volunteer_reviewer ? (
            <Badge tone="neutral">Volontaire Esprit critique</Badge>
          ) : null}
        </div>
      </div>

      {/* Micro-copie bienveillante anti-surcharge (acceptation CSE) */}
      {expert.shield.is_heavily_solicited && alternativeExpertName ? (
        <small className="text-warn">
          Score temporairement lissé pour préserver son temps — vous pouvez aussi solliciter{" "}
          <strong>{alternativeExpertName}</strong>.
        </small>
      ) : null}

      {/* Waterfall visuel du score (SVG pur, zéro style inline) */}
      <ScoreWaterfall breakdown={b} shield={expert.shield} />

      {/* Preuves explicables en puces typées */}
      <div>
        <small className="text-secondary">
          <strong>Pourquoi ce profil est recommandé :</strong>
        </small>
        {expert.evidence.length === 0 ? (
          <p className="muted mt-1 mb-0">Correspondance faible sur les critères disponibles.</p>
        ) : (
          <div className="evidence-pills">
            {expert.evidence.map((ev, idx) => (
              <span
                key={`${ev.source}-${ev.label}-${idx}`}
                className={`evidence-pill ${ev.visibility === "restricted" ? "evidence-pill-restricted" : ""}`.trim()}
                title={ev.detail ?? undefined}
              >
                <Icon name={sourceIcon(ev.source)} size={13} />
                <span className="evidence-pill-kind">{sourceLabel(ev.source)} :</span>
                <span>{ev.label}</span>
                {ev.visibility === "restricted" ? <Icon name="lock" size={11} /> : null}
                <span className="mono muted">
                  {ev.source === "rerouting"
                    ? `${ev.score >= 0 ? "+" : ""}${ev.score.toFixed(3)}`
                    : formatPercent(ev.score)}
                </span>
              </span>
            ))}
          </div>
        )}
      </div>

      <details>
        <summary>Comprendre le classement (boîte blanche — score {expert.score.toFixed(3)})</summary>
        <div className="card-muted stack-sm mt-2">
          <div className="mono">{b.formula_summary}</div>
          {hasRenormalization ? (
            <small className="text-secondary">
              Renormalisation appliquée : aucun projet accessible n&apos;a matché pour vos droits
              ACL ; les poids Compétences et Fiche de poste ont été rééquilibrés proportionnellement.
            </small>
          ) : null}
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Composante (poids runtime)</th>
                  <th>Brut</th>
                  <th>Contribution</th>
                  <th>Pondéré / Facteur</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Projets accessibles ({wInit} %)</td>
                  <td className="mono">{b.initiatives_score.toFixed(3)}</td>
                  <td className="progress-inline-cell">
                    <progress
                      className="apix-progress"
                      value={Math.round(b.initiatives_score * 100)}
                      max={100}
                    />
                  </td>
                  <td className="mono">{b.weighted_initiatives.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Compétences validées ({wSkills} %)</td>
                  <td className="mono">{b.skills_score.toFixed(3)}</td>
                  <td className="progress-inline-cell">
                    <progress
                      className="apix-progress apix-progress-amber"
                      value={Math.round(b.skills_score * 100)}
                      max={100}
                    />
                  </td>
                  <td className="mono">{b.weighted_skills.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Fiche de poste ({wJob} %)</td>
                  <td className="mono">{b.job_description_score.toFixed(3)}</td>
                  <td className="progress-inline-cell">
                    <progress
                      className="apix-progress apix-progress-slate"
                      value={Math.round(b.job_description_score * 100)}
                      max={100}
                    />
                  </td>
                  <td className="mono">{b.weighted_job_description.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Bonus / Malus rerouting</td>
                  <td className="mono">—</td>
                  <td className="muted">—</td>
                  <td className="mono">
                    {b.rerouting_bonus >= 0 ? "+" : ""}
                    {b.rerouting_bonus.toFixed(3)}
                  </td>
                </tr>
                <tr>
                  <td>Fraîcheur temporelle</td>
                  <td className="mono">—</td>
                  <td className="muted">—</td>
                  <td className="mono">× {b.freshness_factor.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Bouclier d&apos;équité (7 j)</td>
                  <td className="mono">×{expert.shield.load_multiplier.toFixed(2)}</td>
                  <td className="muted">
                    {expert.shield.load_7d}/{expert.shield.weekly_quota_max}
                  </td>
                  <td className="mono">× {b.smoothing_factor.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Protection hiérarchique (niv. {expert.hierarchy_level})</td>
                  <td className="mono">—</td>
                  <td className="muted">—</td>
                  <td className="mono">× {b.hierarchy_factor.toFixed(3)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </details>

      {!expert.urgency_check.allowed && expert.urgency_check.reason ? (
        <div className="alert alert-warn mb-0">
          <Icon name="alert" size={16} />
          <div className="alert-body">
            <strong>Restriction d&apos;urgence :</strong> {expert.urgency_check.reason}
          </div>
        </div>
      ) : null}

      <div className="row-between">
        <small className="muted">
          Sollicitations sur 7 j :{" "}
          <span className="mono">
            {expert.shield.load_7d}/{expert.shield.weekly_quota_max}
          </span>
        </small>
        <div className="row">
          {!isSolicitationSaved ? (
            <button
              type="button"
              className="primary"
              disabled={!expert.urgency_check.allowed}
              onClick={() => onRequestContact(expert.user_id)}
            >
              <Icon name="messages" size={15} />
              <span>Mettre en relation</span>
            </button>
          ) : (
            <button type="button" className="ok" onClick={onToggleContact}>
              <Icon name="check" size={15} />
              <span>
                {isContactOpen ? "Masquer le message" : "Ouvrir le message enregistré"}
              </span>
            </button>
          )}
        </div>
      </div>

      {useInlineContact && isContactOpen ? (
        <ContactPanel
          contact={expert.contact}
          title={`Message contextualisé pour ${expert.full_name}`}
        />
      ) : null}
    </article>
  );
}
