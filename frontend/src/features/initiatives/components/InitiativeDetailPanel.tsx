import { useState } from "react";
import { Badge } from "../../../shared/components/Badge";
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
  onClose: () => void;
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
  onClose,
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
    <section className="card stack" aria-label="Détail de l'initiative">
      <div className="row-between">
        <div>
          <h2>{detail.title}</h2>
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
              {visibilityLabel(detail.visibility)}
            </Badge>
            <Badge>{detail.department_name}</Badge>
            {detail.allowed_group_codes.length > 0 ? (
              <small className="mono muted">ACL : {detail.allowed_group_codes.join(", ")}</small>
            ) : null}
          </div>
        </div>
        <button type="button" onClick={onClose}>
          Fermer
        </button>
      </div>

      {/* Paternité horodatée inaltérable */}
      <div className="card-muted stack">
        <div>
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
          <div>
            <small className="muted">
              Validée par {detail.validated_by_name} le {formatDateTime(detail.validated_at)}
              {detail.validation_comment ? ` — « ${detail.validation_comment} »` : ""}
            </small>
          </div>
        ) : null}
      </div>

      <div>
        <strong>Résumé public :</strong>
        <p>{detail.public_summary}</p>
      </div>

      <div>
        <strong>Description détaillée :</strong>
        {detail.is_summary_redacted ? (
          <p className="alert alert-warn" style={{ marginTop: "0.25rem", marginBottom: 0 }}>
            Accès restreint (<code>summary_only</code>) : vous n&apos;êtes pas membre d&apos;un
            groupe habilité pour lire la description détaillée de ce projet.
          </p>
        ) : detail.full_description ? (
          <p>{detail.full_description}</p>
        ) : (
          <p className="muted">Non renseignée.</p>
        )}
      </div>

      {detail.archive_reason ? (
        <div className="alert alert-error" style={{ marginBottom: 0 }}>
          <strong>Motif d&apos;archivage :</strong> {detail.archive_reason}
        </div>
      ) : null}

      {detail.skills.length > 0 ? (
        <div className="row">
          <strong>Compétences :</strong>
          {detail.skills.map((sk) => (
            <Badge key={sk}>{sk}</Badge>
          ))}
        </div>
      ) : null}

      <div>
        <strong>Membres ({detail.members.length}) :</strong>
        <ul style={{ margin: "0.25rem 0 0 1.2rem", padding: 0 }}>
          {detail.members.map((m) => (
            <li key={`${m.user_id}-${m.role}`}>
              {m.full_name} ({m.department_name}) — <Badge>{m.role}</Badge>
            </li>
          ))}
        </ul>
      </div>

      {detail.links.length > 0 ? (
        <div>
          <strong>Historique des liens &amp; fusions :</strong>
          <ul style={{ margin: "0.25rem 0 0 1.2rem", padding: 0 }}>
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
        <div className="card-muted stack">
          <div className="row-between">
            <strong>Mode « Esprit critique »</strong>
            <button type="button" onClick={() => onLoadCriticalFriends(detail.id)}>
              Suggérer des profils contradicteurs
            </button>
          </div>
          {criticalFriends.length > 0 ? (
            <ul style={{ margin: 0, paddingLeft: "1.2rem" }}>
              {criticalFriends.map((cf) => (
                <li key={cf.user_id} style={{ marginBottom: "0.35rem" }}>
                  <strong>{cf.full_name}</strong> ({cf.job_title ?? "—"}, {cf.department_name}) —{" "}
                  <span className="muted">{cf.reason}</span> ·{" "}
                  <a href={`mailto:${cf.email}`}>{cf.email}</a>
                </li>
              ))}
            </ul>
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
        <div className="grid-2">
          <form
            className="card-muted stack"
            onSubmit={(e) => {
              e.preventDefault();
              onChangeStatus(detail.id, nextStatus, archiveReason);
            }}
          >
            <strong>Changer le statut</strong>
            <select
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
            <button type="submit">Mettre à jour</button>
          </form>

          {detail.status !== "archived" ? (
            <form
              className="card-muted stack"
              onSubmit={(e) => {
                e.preventDefault();
                if (mergeTargetId) {
                  onMerge(detail.id, mergeTargetId, mergeNotes);
                }
              }}
            >
              <strong>Fusionner dans une autre initiative</strong>
              <select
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
              <button type="submit">Fusionner (conserver paternité)</button>
            </form>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
