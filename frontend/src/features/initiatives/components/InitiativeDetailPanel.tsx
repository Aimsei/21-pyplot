import { useState } from "react";
import { Alert } from "../../../shared/components/Alert";
import { AvatarHex } from "../../../shared/components/AvatarHex";
import { Badge } from "../../../shared/components/Badge";
import { Icon } from "../../../shared/components/Icon";
import { formatDateTime, visibilityLabel } from "../../../shared/services/formatters";
import type {
  CriticalFriend,
  Initiative,
  InitiativeDetail,
  InitiativeStatus,
} from "../../../shared/types/api";
import { PaternityCertificate } from "./PaternityCertificate";

interface InitiativeDetailPanelProps {
  detail: InitiativeDetail;
  allInitiatives: Initiative[];
  canEdit: boolean;
  criticalFriendEnabled: boolean;
  criticalFriends: CriticalFriend[];
  onClose?: () => void;
  onChangeStatus: (id: string, status: InitiativeStatus, archiveReason?: string) => void;
  onMerge: (sourceId: string, targetId: string, notes: string) => void;
  onLoadCriticalFriends: (id: string) => void;
}

export function InitiativeDetailPanel({
  detail,
  allInitiatives,
  canEdit,
  criticalFriendEnabled,
  criticalFriends,
  onChangeStatus,
  onMerge,
  onLoadCriticalFriends,
}: InitiativeDetailPanelProps) {
  const [nextStatus, setNextStatus] = useState<InitiativeStatus>(detail.status);
  const [archiveReason, setArchiveReason] = useState(detail.archive_reason ?? "");
  const [mergeTargetId, setMergeTargetId] = useState("");
  const [mergeNotes, setMergeNotes] = useState("");

  const mergeTargets = allInitiatives.filter(
    (it) => it.id !== detail.id && it.status !== "archived",
  );

  return (
    <div className="stack" aria-label="Détail du projet">
      <div className="row">
        <Badge tone={detail.status === "archived" ? "danger" : "info"}>
          {detail.status_label}
        </Badge>
        <Badge
          tone={
            detail.visibility === "restricted"
              ? "danger"
              : detail.visibility === "summary_only"
                ? "warn"
                : "ok"
          }
        >
          <Icon
            name={
              detail.visibility === "restricted"
                ? "lock"
                : detail.visibility === "summary_only"
                  ? "lock-open"
                  : "globe"
            }
            size={12}
          />
          <span>{visibilityLabel(detail.visibility)}</span>
        </Badge>
        <Badge>{detail.department_name}</Badge>
      </div>

      {/* Origine claire et simple */}
      <div className="card-muted stack-xs">
        <div className="text-secondary">
          Proposé par <strong>{detail.created_by_name}</strong> le{" "}
          {formatDateTime(detail.created_at)}
          {detail.co_initiators.length > 0 ? (
            <span>
              {" "}
              · Avec <strong>{detail.co_initiators.join(", ")}</strong>
            </span>
          ) : null}
        </div>
        {detail.validated_by_name ? (
          <small className="muted">
            Validé par {detail.validated_by_name} le {formatDateTime(detail.validated_at)}
            {detail.validation_comment ? ` : « ${detail.validation_comment} »` : ""}
          </small>
        ) : null}
        <PaternityCertificate detail={detail} />
      </div>

      <div className="stack-xs">
        <strong>En bref</strong>
        <p className="mb-0">{detail.public_summary}</p>
      </div>

      <div className="stack-xs">
        <strong>Détails</strong>
        {detail.is_summary_redacted ? (
          <Alert tone="warn">
            Les détails de ce projet sont réservés aux membres autorisés.
          </Alert>
        ) : detail.full_description ? (
          <p className="mb-0">{detail.full_description}</p>
        ) : (
          <p className="muted mb-0">Aucune précision supplémentaire.</p>
        )}
      </div>

      {detail.archive_reason ? (
        <Alert tone="error">
          <strong>Raison de l&apos;archivage :</strong> {detail.archive_reason}
        </Alert>
      ) : null}

      {detail.skills.length > 0 ? (
        <div className="stack-xs">
          <strong>Compétences clés ({detail.skills.length})</strong>
          <div className="row">
            {detail.skills.map((sk) => (
              <Badge key={sk}>{sk}</Badge>
            ))}
          </div>
        </div>
      ) : null}

      <div className="stack-xs">
        <strong>Équipe ({detail.members.length})</strong>
        <ul className="unstyled-list">
          {detail.members.map((m) => (
            <li key={`${m.user_id}-${m.role}`} className="row-between card-muted">
              <div className="user-cell">
                <AvatarHex name={m.full_name} size="sm" />
                <div className="user-cell-info">
                  <span className="user-cell-name">{m.full_name}</span>
                  <small className="user-cell-email">{m.department_name}</small>
                </div>
              </div>
              <Badge>{m.role}</Badge>
            </li>
          ))}
        </ul>
      </div>

      {detail.links.length > 0 ? (
        <div className="stack-xs">
          <strong>Projets liés</strong>
          <ul className="clean-list">
            {detail.links.map((lnk) => (
              <li key={lnk.id}>
                <Badge tone="info">{lnk.link_type}</Badge> « {lnk.source_title} » → «{" "}
                {lnk.target_title} »{lnk.notes ? ` (${lnk.notes})` : ""}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {/* Regard extérieur */}
      {criticalFriendEnabled ? (
        <div className="card-muted stack-sm no-print">
          <div className="row-between">
            <strong>Demander un regard extérieur</strong>
            <button
              type="button"
              className="btn-sm"
              onClick={() => onLoadCriticalFriends(detail.id)}
            >
              <Icon name="sparkles" size={14} />
              <span>Proposer des collègues</span>
            </button>
          </div>
          {criticalFriends.length > 0 ? (
            <div className="stack-sm">
              {criticalFriends.map((cf) => (
                <div key={cf.user_id} className="cf-card">
                  <div className="user-cell">
                    <AvatarHex name={cf.full_name} size="sm" />
                    <div className="stack-xs">
                      <div className="row">
                        <strong>{cf.full_name}</strong>
                        <Badge tone="amber">Autre équipe</Badge>
                      </div>
                      <small className="muted">
                        {cf.job_title ? `${cf.job_title} · ` : ""}
                        {cf.department_name}
                      </small>
                      <small className="text-secondary">{cf.reason}</small>
                      {cf.complementary_skills.length > 0 ? (
                        <div className="row">
                          {cf.complementary_skills.map((sk) => (
                            <Badge key={sk}>{sk}</Badge>
                          ))}
                        </div>
                      ) : null}
                    </div>
                  </div>
                  <a
                    href={`mailto:${cf.email}?subject=${encodeURIComponent(`Avis sur le projet : ${detail.title}`)}`}
                    className="btn-link btn-sm"
                  >
                    <Icon name="mail" size={13} />
                    <span>Inviter</span>
                  </a>
                </div>
              ))}
            </div>
          ) : (
            <small className="muted">
              Identifie jusqu&apos;à 3 collègues d&apos;autres équipes avec des compétences
              complémentaires pour enrichir le projet.
            </small>
          )}
        </div>
      ) : null}

      {/* Actions sur le projet */}
      {canEdit ? (
        <div className="stack-sm no-print">
          <form
            className="card-muted stack-sm"
            onSubmit={(e) => {
              e.preventDefault();
              onChangeStatus(detail.id, nextStatus, archiveReason);
            }}
          >
            <strong>Mettre à jour le statut</strong>
            <select
              aria-label="Nouveau statut"
              value={nextStatus}
              onChange={(e) => setNextStatus(e.target.value as InitiativeStatus)}
            >
              <option value="idea">Idée</option>
              <option value="scoping">En cadrage</option>
              <option value="in_progress">En cours</option>
              <option value="deployed">Déployé</option>
              <option value="archived">Archivé (raison demandée)</option>
            </select>
            {nextStatus === "archived" ? (
              <input
                type="text"
                required
                placeholder="Pourquoi ce projet est-il archivé ?"
                value={archiveReason}
                onChange={(e) => setArchiveReason(e.target.value)}
              />
            ) : null}
            <div>
              <button type="submit" className="btn-sm primary">
                Enregistrer
              </button>
            </div>
          </form>

          {detail.status !== "archived" ? (
            <form
              className="card-muted stack-sm"
              onSubmit={(e) => {
                e.preventDefault();
                if (mergeTargetId) {
                  onMerge(detail.id, mergeTargetId, mergeNotes);
                }
              }}
            >
              <strong>Rassembler avec un autre projet</strong>
              <select
                aria-label="Projet cible de fusion"
                value={mergeTargetId}
                onChange={(e) => setMergeTargetId(e.target.value)}
                required
              >
                <option value="">Choisir le projet cible…</option>
                {mergeTargets.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title} ({t.status_label})
                  </option>
                ))}
              </select>
              <input
                type="text"
                placeholder="Commentaire (optionnel)"
                value={mergeNotes}
                onChange={(e) => setMergeNotes(e.target.value)}
              />
              <div>
                <button type="submit" className="btn-sm">
                  Fusionner les deux projets
                </button>
              </div>
            </form>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
