import { useState } from "react";
import { Badge } from "../../../shared/components/Badge";
import { Icon } from "../../../shared/components/Icon";
import { SafeLink } from "../../../shared/components/SafeLink";
import { formatDate, questionStatusLabel } from "../../../shared/services/formatters";
import type { Question, QuestionDetail, UserDirectoryItem } from "../../../shared/types/api";
import { RerouteChain } from "./RerouteChain";

interface QuestionFeedbackCardProps {
  question: Question;
  detail?: QuestionDetail;
  isAuthor: boolean;
  canReroute: boolean;
  directory: UserDirectoryItem[];
  onLoadDetail: (id: string) => void;
  onVote: (id: string, isUseful: boolean) => void;
  onResolve: (
    id: string,
    status: "resolved" | "unresolved" | "unknown",
    notes: string,
    linksRaw: string,
    attachmentRef: string,
  ) => void;
  onReroute: (id: string, toUserId: string, reason: string) => void;
}

export function QuestionFeedbackCard({
  question,
  detail,
  isAuthor,
  canReroute,
  directory,
  onLoadDetail,
  onVote,
  onResolve,
  onReroute,
}: QuestionFeedbackCardProps) {
  const [showResolve, setShowResolve] = useState(false);
  const [showReroute, setShowReroute] = useState(false);

  const [status, setStatus] = useState<"resolved" | "unresolved" | "unknown">(
    question.status === "open" ? "resolved" : question.status,
  );
  const [notes, setNotes] = useState(question.resolution_notes ?? "");
  const [linksRaw, setLinksRaw] = useState(question.resolution_links.join("\n"));
  const [attachmentRef, setAttachmentRef] = useState(question.resolution_attachment_ref ?? "");

  const [toUserId, setToUserId] = useState("");
  const [rerouteReason, setRerouteReason] = useState("");

  const candidates = directory.filter((u) => u.id !== question.final_referent_id);

  return (
    <article className="card stack-sm">
      <div className="row-between-top">
        <h3>{question.question_text}</h3>
        <div className="row">
          {question.visibility === "restricted" ? (
            <Badge tone="danger">
              <Icon name="lock" size={12} />
              <span>
                Restreinte
                {question.allowed_group_codes.length > 0
                  ? ` (${question.allowed_group_codes.join(", ")})`
                  : ""}
              </span>
            </Badge>
          ) : null}
          {question.is_private_ephemeral ? <Badge tone="warn">Privée</Badge> : null}
          <Badge tone={question.status === "resolved" ? "ok" : "warn"}>
            {questionStatusLabel(question.status)}
          </Badge>
          {question.is_expired ? <Badge tone="danger">Expirée</Badge> : null}
          {question.is_temporary && !question.is_expired ? (
            <Badge tone="warn">Expire le {formatDate(question.expires_at)}</Badge>
          ) : null}
        </div>
      </div>

      <small className="muted">
        Demandeur : {question.author_name ?? "-"} · Référent actuel :{" "}
        <strong>{question.final_referent_name ?? "-"}</strong> · Créée le{" "}
        {formatDate(question.created_at)} · Utilité : {question.usefulness_score}
        {question.reroute_count > 0 ? ` · ${question.reroute_count} redirection(s)` : ""}
      </small>

      {question.resolution_notes || question.resolution_links.length > 0 ? (
        <blockquote className="resolution-quote stack-xs">
          <small className="muted">
            <strong>Compte-rendu libre</strong>
          </small>
          {question.resolution_notes ? <p className="mb-0">{question.resolution_notes}</p> : null}
          {question.resolution_links.length > 0 ? (
            <ul className="clean-list">
              {question.resolution_links.map((lnk) => (
                <li key={lnk}>
                  <SafeLink href={lnk} />
                </li>
              ))}
            </ul>
          ) : null}
          {question.resolution_attachment_ref ? (
            <small className="muted">
              Pièce jointe : <span className="mono">{question.resolution_attachment_ref}</span>
            </small>
          ) : null}
        </blockquote>
      ) : null}

      <div className="row-between">
        <div className="row">
          {isAuthor ? (
            <button
              type="button"
              className="ok btn-sm"
              onClick={() => {
                setShowReroute(false);
                setShowResolve((v) => !v);
              }}
            >
              <Icon name="check" size={14} />
              <span>
                {showResolve
                  ? "Fermer la clôture"
                  : question.status === "resolved"
                    ? "Modifier le compte-rendu"
                    : "Marquer résolu"}
              </span>
            </button>
          ) : null}

          {canReroute ? (
            <button
              type="button"
              className={!isAuthor ? "primary btn-sm" : "btn-sm"}
              onClick={() => {
                setShowResolve(false);
                setShowReroute((v) => !v);
              }}
            >
              <Icon name="reroute" size={14} />
              <span>
                {showReroute
                  ? "Annuler"
                  : isAuthor
                    ? "Pas le bon référent"
                    : "Rediriger vers un collègue"}
              </span>
            </button>
          ) : null}

          {question.reroute_count > 0 ? (
            <button type="button" className="btn-sm ghost" onClick={() => onLoadDetail(question.id)}>
              Voir les redirections ({question.reroute_count})
            </button>
          ) : null}
        </div>

        {/* Pas de vote Utile / Pas utile sur ses propres questions ; re-cliquer retire le vote */}
        {!isAuthor ? (
          <div className="row">
            <button
              type="button"
              aria-pressed={question.my_vote === true}
              title={
                question.my_vote === true
                  ? "Cliquer à nouveau pour retirer votre vote"
                  : "Marquer comme utile"
              }
              className={question.my_vote === true ? "primary btn-sm" : "btn-sm"}
              onClick={() => onVote(question.id, true)}
            >
              <Icon name="thumbs-up" size={13} />
              <span>Utile</span>
            </button>
            <button
              type="button"
              aria-pressed={question.my_vote === false}
              title={
                question.my_vote === false
                  ? "Cliquer à nouveau pour retirer votre vote"
                  : "Marquer comme pas utile"
              }
              className={question.my_vote === false ? "danger btn-sm" : "btn-sm"}
              onClick={() => onVote(question.id, false)}
            >
              <Icon name="thumbs-down" size={13} />
              <span>Pas utile</span>
            </button>
          </div>
        ) : null}
      </div>

      {detail && detail.reroutes.length > 0 ? (
        <RerouteChain
          reroutes={detail.reroutes}
          finalReferentName={question.final_referent_name}
          departmentByUserId={Object.fromEntries(
            directory.map((u) => [u.id, u.department_name]),
          )}
        />
      ) : null}

      {showResolve && isAuthor ? (
        <form
          className="card-muted stack-sm"
          onSubmit={(e) => {
            e.preventDefault();
            onResolve(question.id, status, notes, linksRaw, attachmentRef);
            setShowResolve(false);
          }}
        >
          <strong>Clôture (réservée au demandeur, compte-rendu optionnel)</strong>
          <label className="field">
            <span>Statut</span>
            <select
              value={status}
              onChange={(e) =>
                setStatus(e.target.value as "resolved" | "unresolved" | "unknown")
              }
            >
              <option value="resolved">Résolu</option>
              <option value="unresolved">Non résolu</option>
              <option value="unknown">Ne sait pas</option>
            </select>
          </label>
          <label className="field">
            <span>Compte-rendu libre (optionnel, non retraité automatiquement)</span>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Quelques phrases utiles pour le prochain collègue…"
            />
          </label>
          <label className="field">
            <span>Liens associés (un par ligne, https:// uniquement)</span>
            <textarea
              rows={2}
              value={linksRaw}
              onChange={(e) => setLinksRaw(e.target.value)}
              placeholder="https://gitlab.internal/..."
            />
          </label>
          <label className="field">
            <span>Référence pièce jointe / capture (optionnel)</span>
            <input
              type="text"
              value={attachmentRef}
              onChange={(e) => setAttachmentRef(e.target.value)}
              placeholder="Ex : procedure-mtls-v2.pdf"
            />
          </label>
          <div className="row">
            <button type="submit" className="primary btn-sm">
              Enregistrer la clôture
            </button>
            <button type="button" className="btn-sm" onClick={() => setShowResolve(false)}>
              Annuler
            </button>
          </div>
        </form>
      ) : null}

      {showReroute && canReroute ? (
        <form
          className="card-muted stack-sm"
          onSubmit={(e) => {
            e.preventDefault();
            onReroute(question.id, toUserId, rerouteReason);
            setShowReroute(false);
            setToUserId("");
            setRerouteReason("");
          }}
        >
          <strong>Rediriger vers le bon référent</strong>
          <label className="field">
            <span>Nouveau référent</span>
            <select value={toUserId} onChange={(e) => setToUserId(e.target.value)} required>
              <option value="">Choisir un collègue…</option>
              {candidates.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.full_name} · {u.job_title ?? u.role} ({u.department_name})
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Motif de redirection (optionnel)</span>
            <input
              type="text"
              value={rerouteReason}
              onChange={(e) => setRerouteReason(e.target.value)}
              placeholder="Ex : Géré plutôt par l'équipe PKI"
            />
          </label>
          <div className="row">
            <button type="submit" className="primary btn-sm">
              Confirmer la redirection
            </button>
            <button type="button" className="btn-sm" onClick={() => setShowReroute(false)}>
              Annuler
            </button>
          </div>
        </form>
      ) : null}
    </article>
  );
}
