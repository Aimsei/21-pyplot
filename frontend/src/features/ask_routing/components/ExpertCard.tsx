import { Badge, type BadgeTone } from "../../../shared/components/Badge";
import { ContactPanel } from "../../../shared/components/ContactPanel";
import { HexGauge } from "../../../shared/components/HexGauge";
import { formatPercent } from "../../../shared/services/formatters";
import type { ExpertRecommendation, MessagingChannel } from "../../../shared/types/api";
import { ScoreWaterfall } from "./ScoreWaterfall";

interface ExpertCardProps {
  expert: ExpertRecommendation;
  rank: number;
  isContactOpen: boolean;
  isSolicitationSaved: boolean;
  onRequestContact: (userId: string, channel?: MessagingChannel) => void;
  onToggleContact: () => void;
}

function badgeToneForShield(label: string): BadgeTone {
  if (label.includes("Très sollicité")) return "warn";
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
      return "Fiche de poste";
    case "rerouting":
      return "Rerouting";
    default:
      return src;
  }
}

export function ExpertCard({
  expert,
  rank,
  isContactOpen,
  isSolicitationSaved,
  onRequestContact,
  onToggleContact,
}: ExpertCardProps) {
  const b = expert.breakdown;
  return (
    <article className="card stack">
      <div className="row-between">
        <div className="row" style={{ gap: "var(--space-3)" }}>
          <span className="avatar-hex" style={{ background: "#1A2E4C" }} aria-hidden="true">
            {expert.full_name
              .split(/\s+/)
              .map((p) => p[0] ?? "")
              .join("")
              .slice(0, 2)
              .toUpperCase()}
          </span>
          <div>
            <h3>
              #{rank} — {expert.full_name}
            </h3>
            <small className="muted">
              {expert.job_title ?? "Poste non renseigné"} · {expert.department_name} ·{" "}
              <span className="mono">{expert.email}</span>
            </small>
          </div>
        </div>

        <div className="row">
          <Badge tone="info">
            <HexGauge score={expert.score} label="" />
          </Badge>
          {expert.shield.badges.map((lbl) => (
            <Badge key={lbl} tone={badgeToneForShield(lbl)}>
              {lbl}
            </Badge>
          ))}
          {expert.is_volunteer_reviewer ? (
            <Badge tone="neutral">Volontaire Esprit critique</Badge>
          ) : null}
        </div>
      </div>

      {/* Waterfall visuel du score */}
      <ScoreWaterfall breakdown={b} shield={expert.shield} />

      {/* Preuves explicables (Boîte blanche) */}
      <div>
        <strong>Pourquoi ce profil est recommandé :</strong>
        {expert.evidence.length === 0 ? (
          <p className="muted">Correspondance faible sur les critères disponibles.</p>
        ) : (
          <ul style={{ margin: "0.3rem 0 0 1.2rem", padding: 0 }}>
            {expert.evidence.map((ev, idx) => (
              <li key={`${ev.source}-${ev.label}-${idx}`}>
                <Badge>{sourceLabel(ev.source)}</Badge> <strong>{ev.label}</strong>
                {ev.detail ? <span className="muted"> — {ev.detail}</span> : null}{" "}
                <span className="mono muted">
                  ({ev.source === "rerouting" ? `${ev.score >= 0 ? "+" : ""}${ev.score.toFixed(3)}` : formatPercent(ev.score)})
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <details>
        <summary>Détail transparent du score (boîte blanche)</summary>
        <div className="card-muted stack" style={{ marginTop: "0.4rem" }}>
          <div className="mono">{b.formula_summary}</div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Composante</th>
                  <th>Brut</th>
                  <th>Pondéré / Facteur</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Projets accessibles (50 %)</td>
                  <td className="mono">{b.initiatives_score.toFixed(3)}</td>
                  <td className="mono">{b.weighted_initiatives.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Compétences validées non masquées (35 %)</td>
                  <td className="mono">{b.skills_score.toFixed(3)}</td>
                  <td className="mono">{b.weighted_skills.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Fiche de poste (15 %)</td>
                  <td className="mono">{b.job_description_score.toFixed(3)}</td>
                  <td className="mono">{b.weighted_job_description.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Bonus / Malus rerouting</td>
                  <td className="mono">—</td>
                  <td className="mono">
                    {b.rerouting_bonus >= 0 ? "+" : ""}
                    {b.rerouting_bonus.toFixed(3)}
                  </td>
                </tr>
                <tr>
                  <td>Fraîcheur temporelle</td>
                  <td className="mono">—</td>
                  <td className="mono">× {b.freshness_factor.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>
                    Bouclier lissage ({expert.shield.load_7d}/{expert.shield.weekly_quota_max} cette
                    semaine)
                  </td>
                  <td className="mono">charge ×{expert.shield.load_multiplier.toFixed(2)}</td>
                  <td className="mono">× {b.smoothing_factor.toFixed(3)}</td>
                </tr>
                <tr>
                  <td>Protection hiérarchique (niv. {expert.hierarchy_level})</td>
                  <td className="mono">—</td>
                  <td className="mono">× {b.hierarchy_factor.toFixed(3)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </details>

      {!expert.urgency_check.allowed && expert.urgency_check.reason ? (
        <div className="alert alert-warn" style={{ marginBottom: 0 }}>
          <strong>Restriction d&apos;urgence :</strong> {expert.urgency_check.reason}
        </div>
      ) : null}

      <div className="row-between">
        <small className="muted">
          Charge 7j : {expert.shield.load_7d} / {expert.shield.weekly_quota_max} sollicitations
        </small>
        <div className="row">
          {!isSolicitationSaved ? (
            <button
              type="button"
              className="primary"
              disabled={!expert.urgency_check.allowed}
              onClick={() => onRequestContact(expert.user_id)}
            >
              Mettre en relation (enregistrer &amp; préparer message)
            </button>
          ) : (
            <button type="button" onClick={onToggleContact}>
              {isContactOpen ? "Masquer le message" : "Afficher le message enregistré ✓"}
            </button>
          )}
        </div>
      </div>

      {isContactOpen ? (
        <ContactPanel
          contact={expert.contact}
          title={`Message contextualisé pour ${expert.full_name}`}
        />
      ) : null}
    </article>
  );
}
