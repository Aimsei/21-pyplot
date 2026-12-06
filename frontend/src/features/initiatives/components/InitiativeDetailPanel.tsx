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
    <div className="stack" aria-label="Détail de l'initiative">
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
        {detail.allowed_group_codes.length > 0 ? (
          <small className="mono muted">ACL : {detail.allowed_group_codes.join(", ")}</small>
        ) : null}
      </div>

      {/* Paternité horodatée inaltérable + certificat SHA-256 */}
      <div className="card-muted stack-sm">
        <div className="text-secondary">
          <strong>Paternité horodatée (inaltérable) :</strong> initiée par{" "}
          <strong>{detail.created_by_name}</strong> le {formatDateTime(detail.created_at)}
          {detail.co_initiators.length > 0 ? (
            <span>
              {" "}
              · Co-initiateurs (incluant fusions) :{" "}
              <strong>{detail.co_initiators.join(", ")}</strong>
            </span>
          ) : null}
        </div>
        <PaternityCertificate detail={detail} />
        {detail.validated_by_name ? (
          <small className="muted">
            Validée par {detail.validated_by_name} le {formatDateTime(detail.validated_at)}
            {detail.validation_comment ? ` — « ${detail.validation_comment} »` : ""}
          </small>
        ) : null}
      </div>

      <div className="stack-xs">
        <strong>Résumé public</strong>
        <p className="mb-0">{detail.public_summary}</p>
      </div>

      <div className="stack-xs">
        <strong>Description détaillée</strong>
        {detail.is_summary_redacted ? (
          <Alert tone="warn">
            Accès restreint (<code>summary_only</code>) : vous n&apos;êtes pas membre d&apos;un
            groupe habilité pour lire la description détaillée de ce projet.
          </Alert>
        ) : detail.full_description ? (
          <p className="mb-0">{detail.full_description}</p>
        ) : (
          <p className="muted mb-0">Non renseignée.</p>
        )}
      </div>

      {detail.archive_reason ? (
        <Alert tone="error">
          <strong>Motif d&apos;archivage :</strong> {detail.archive_reason}
        </Alert>
      ) : null}

      {detail.skills.length > 0 ? (
        <div className="stack-xs">
          <strong>Compétences ({detail.skills.length})</strong>
          <div className="row">
            {detail.skills.map((sk) => (
              <Badge key={sk}>{sk}</Badge>
            ))}
          </div>
        </div>
      ) : null}

      <div className="stack-xs">
        <strong>Membres ({detail.members.length})</strong>
        <ul className="unstyled-list">
          {detail.members.map((m) => (
            <li key={`${m.user_id}-${m.role}`} className="row-between card-muted">
              <div className="row">
                <AvatarHex name={m.full_name} size="sm" />
                <div>
                  <strong>{m.full_name}</strong>
                  <br />
                  <small className="muted">{m.department_name}</small>
                </div>
              </div>
              <Badge>{m.role}</Badge>
            </li>
          ))}
        </ul>
      </div>

      {detail.links.length > 0 ? (
        <div className="stack-xs">
          <strong>Historique des liens &amp; fusions</strong>
          <ul className="clean-list">
            {detail.links.map((lnk) => (
              <li key={lnk.id}>
                <Badge tone="info">{lnk.link_type}</Badge> « {lnk.source_title} » → «{" "}
                {lnk.target_title} »{lnk.notes ? ` — ${lnk.notes}` : ""}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {/* Mode Esprit critique */}
      {criticalFriendEnabled ? (
        <div className="card-muted stack-sm no-print">
          <div className="row-between">
            <strong>Mode « Esprit critique »</strong>
            <button
              type="button"
              className="btn-sm"
              onClick={() => onLoadCriticalFriends(detail.id)}
            >
              <Icon name="sparkles" size={14} />
              <span>Suggérer des pairs</span>
            </button>
          </div>
          {criticalFriends.length > 0 ? (
            <div className="stack-sm">
              {criticalFriends.map((cf) => (
                <div key={cf.user_id} className="cf-card">
                  <div className="row">
                    <AvatarHex name={cf.full_name} size="sm" />
                    <div className="stack-xs">
                      <div className="row">
                        <strong>{cf.full_name}</strong>
                        <Badge tone="amber">Hors département</Badge>
                      </div>
                      <small className="muted">
                        {cf.job_title ?? "—"} · {cf.department_name}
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
                    href={`mailto:${cf.email}?subject=${encodeURIComponent(`Regard critique : ${detail.title}`)}`}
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
              Sélectionne jusqu&apos;à 3 volontaires d&apos;autres départements aux compétences
              complémentaires pour challenger le cadrage.
            </small>
          )}
        </div>
      ) : null}

      {/* Changement de statut & Fusion */}
      {canEdit ? (
        <div className="stack-sm no-print">
          <form
            className="card-muted stack-sm"
            onSubmit={(e) => {
              e.preventDefault();
              onChangeStatus(detail.id, nextStatus, archiveReason);
            }}
          >
            <strong>Changer le statut</strong>
            <select
              aria-label="Nouveau statut"
              value={nextStatus}
              onChange={(e) => setNextStatus(e.target.value as InitiativeStatus)}
            >
              <option value="idea">Idée</option>
              <option value="scoping">En cadrage</option>
              <option value="in_progress">En cours</option>
              <option value="deployed">Déployé</option>
              <option value="archived">Archivé (motif obligatoire)</option>
            </select>
            {nextStatus === "archived" ? (
              <input
                type="text"
                required
                placeholder="Motif d'archivage obligatoire…"
                value={archiveReason}
                onChange={(e) => setArchiveReason(e.target.value)}
              />
            ) : null}
            <div>
              <button type="submit" className="btn-sm primary">
                Mettre à jour le statut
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
              <strong>Fusionner dans une autre initiative</strong>
              <select
                aria-label="Initiative cible de fusion"
                value={mergeTargetId}
                onChange={(e) => setMergeTargetId(e.target.value)}
                required
              >
                <option value="">Choisir l&apos;initiative cible…</option>
                {mergeTargets.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title} ({t.status_label})
                  </option>
                ))}
              </select>
              <input
                type="text"
                placeholder="Note de fusion (optionnel)"
                value={mergeNotes}
                onChange={(e) => setMergeNotes(e.target.value)}
              />
              <div>
                <button type="submit" className="btn-sm">
                  Fusionner (conserver la paternité)
                </button>
              </div>
            </form>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
