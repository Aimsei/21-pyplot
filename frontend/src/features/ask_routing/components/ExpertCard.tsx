import { AvatarHex } from "../../../shared/components/AvatarHex";
import { Badge, type BadgeTone } from "../../../shared/components/Badge";
import { ContactPanel } from "../../../shared/components/ContactPanel";
import { Icon, type IconName } from "../../../shared/components/Icon";
import type { ExpertRecommendation, MessagingChannel } from "../../../shared/types/api";

interface ExpertCardProps {
  expert: ExpertRecommendation;
  /** Nom d'un pair disponible alternatif proposé en douceur si l'expert est très sollicité. */
  alternativeExpertName?: string | null;
  isContactOpen: boolean;
  isContacting?: boolean;
  isSolicitationSaved: boolean;
  /** Affiche le ContactPanel en mode inline si `true` (par défaut la modale parent gère le contact). */
  useInlineContact?: boolean;
  onRequestContact: (userId: string, channel?: MessagingChannel) => void;
  onToggleContact: () => void;
}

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
    default:
      return "sparkles";
  }
}

/**
 * Carte collègue recommandée — sobre et lisible :
 * identité, disponibilité, projets/compétences pertinents (sans scores chiffrés ni jargon technique)
 * et action directe de mise en relation.
 */
export function ExpertCard({
  expert,
  alternativeExpertName,
  isContactOpen,
  isContacting = false,
  isSolicitationSaved,
  useInlineContact = false,
  onRequestContact,
  onToggleContact,
}: ExpertCardProps) {
  // Ne conserve que les éléments concrets et compréhensibles (projets, compétences, poste — pas de rerouting)
  const visibleEvidence = expert.evidence.filter((ev) => ev.source !== "rerouting").slice(0, 5);

  return (
    <article className="card stack-sm card-interactive">
      <div className="row-between-top">
        <div className="row-md">
          <AvatarHex name={expert.full_name} size="md" />
          <div className="stack-xs">
            <h3>{expert.full_name}</h3>
            <small className="text-secondary">
              {expert.job_title ?? "Poste non renseigné"} · {expert.department_name}
            </small>
          </div>
        </div>

        <div className="row">
          {expert.shield.badges.map((lbl) => (
            <Badge key={lbl} tone={badgeToneForShield(lbl)}>
              {lbl}
            </Badge>
          ))}
        </div>
      </div>

      {expert.shield.is_heavily_solicited && alternativeExpertName ? (
        <small className="text-warn">
          Très sollicité cette semaine — vous pouvez aussi contacter{" "}
          <strong>{alternativeExpertName}</strong>.
        </small>
      ) : null}

      {visibleEvidence.length > 0 ? (
        <div>
          <small className="text-secondary">
            <strong>Pourquoi ce profil est recommandé :</strong>
          </small>
          <div className="evidence-pills">
            {visibleEvidence.map((ev, idx) => (
              <span
                key={`${ev.source}-${ev.label}-${idx}`}
                className={`evidence-pill ${ev.visibility === "restricted" ? "evidence-pill-restricted" : ""}`.trim()}
              >
                <Icon name={sourceIcon(ev.source)} size={13} />
                <span className="evidence-pill-kind">{sourceLabel(ev.source)} :</span>
                <span>{ev.label}</span>
                {ev.visibility === "restricted" ? <Icon name="lock" size={11} /> : null}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      {!expert.urgency_check.allowed && expert.urgency_check.reason ? (
        <div className="alert alert-warn mb-0">
          <Icon name="alert" size={16} />
          <div className="alert-body">
            <strong>Restriction de priorité :</strong> {expert.urgency_check.reason}
          </div>
        </div>
      ) : null}

      <div className="row-between">
        <small className="mono muted">{expert.email}</small>
        <div className="row">
          {!isSolicitationSaved ? (
            <button
              type="button"
              className="primary"
              disabled={!expert.urgency_check.allowed || isContacting}
              onClick={() => onRequestContact(expert.user_id)}
            >
              <Icon name="messages" size={15} />
              <span>{isContacting ? "Préparation…" : "Mettre en relation"}</span>
            </button>
          ) : (
            <button type="button" className="ok" onClick={onToggleContact}>
              <Icon name="check" size={15} />
              <span>{isContactOpen ? "Fermer le message" : "Ouvrir le message"}</span>
            </button>
          )}
        </div>
      </div>

      {useInlineContact && isContactOpen ? (
        <ContactPanel
          contact={expert.contact}
          title={`Message pour ${expert.full_name}`}
        />
      ) : null}
    </article>
  );
}
