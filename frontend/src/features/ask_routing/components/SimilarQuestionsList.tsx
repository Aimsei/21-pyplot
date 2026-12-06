import { useState } from "react";
import { Badge } from "../../../shared/components/Badge";
import { ContactModal } from "../../../shared/components/ContactModal";
import { Icon } from "../../../shared/components/Icon";
import { SafeLink } from "../../../shared/components/SafeLink";
import {
  formatDate,
  formatPercent,
  questionStatusLabel,
} from "../../../shared/services/formatters";
import type { MessagingChannel, SimilarQuestion } from "../../../shared/types/api";

interface SimilarQuestionsListProps {
  questions: SimilarQuestion[];
  onVote: (questionId: string, isUseful: boolean) => void;
  onContactReferent: (questionId: string, referentId: string, channel: MessagingChannel) => void;
}

const DEFAULT_VISIBLE_COUNT = 2;

/**
 * Temps 1 des résultats : bandeau compact « Questions similaires passées » (top 2 visibles par défaut
 * pour garder les experts recommandés au-dessus de la ligne de flottaison).
 */
export function SimilarQuestionsList({
  questions,
  onVote,
  onContactReferent,
}: SimilarQuestionsListProps) {
  const [expanded, setExpanded] = useState(false);
  const [modalQuestion, setModalQuestion] = useState<SimilarQuestion | null>(null);
  // Idempotence UI : évite d'enregistrer plusieurs sollicitations si l'utilisateur clique 3 liens
  const [recordedIds, setRecordedIds] = useState<Record<string, boolean>>({});

  const visible = expanded ? questions : questions.slice(0, DEFAULT_VISIBLE_COUNT);
  const hiddenCount = Math.max(0, questions.length - DEFAULT_VISIBLE_COUNT);

  const handleConfirmChannel = (q: SimilarQuestion, channel: MessagingChannel) => {
    if (!q.final_referent_id || recordedIds[q.id]) return;
    setRecordedIds((prev) => ({ ...prev, [q.id]: true }));
    onContactReferent(q.id, q.final_referent_id, channel);
  };

  return (
    <section aria-labelledby="similar-questions-heading" className="similar-section stack-sm">
      <div className="row-between">
        <div className="stack-xs">
          <h2 id="similar-questions-heading">
            1. Questions similaires passées ({questions.length})
          </h2>
          <small className="muted">
            Un collègue a peut-être déjà documenté la réponse ou identifié le bon référent.
          </small>
        </div>
        {hiddenCount > 0 ? (
          <button
            type="button"
            className="btn-sm"
            onClick={() => setExpanded((v) => !v)}
            aria-expanded={expanded}
          >
            {expanded
              ? "Réduire la liste"
              : `Voir ${hiddenCount} autre${hiddenCount > 1 ? "s" : ""} question${hiddenCount > 1 ? "s" : ""} proche${hiddenCount > 1 ? "s" : ""}`}
          </button>
        ) : null}
      </div>

      {questions.length === 0 ? (
        <p className="muted mb-0">
          Aucune question passée suffisamment proche. Consultez les experts recommandés ci-dessous.
        </p>
      ) : (
        <div className="stack-sm">
          {visible.map((q) => (
            <article key={q.id} className="similar-card stack-sm">
              <div className="row-between-top">
                <h3>{q.question_text}</h3>
                <div className="row">
                  <Badge tone="info">Similarité {formatPercent(q.similarity_score)}</Badge>
                  {q.visibility === "restricted" ? (
                    <Badge tone="danger">
                      <Icon name="lock" size={12} />
                      <span>
                        Restreinte
                        {q.allowed_group_codes.length > 0
                          ? ` (${q.allowed_group_codes.join(", ")})`
                          : ""}
                      </span>
                    </Badge>
                  ) : null}
                  {q.is_private_ephemeral ? <Badge tone="warn">Privée</Badge> : null}
                  <Badge tone={q.status === "resolved" ? "ok" : "neutral"}>
                    {questionStatusLabel(q.status)}
                  </Badge>
                  <Badge tone={q.is_expired ? "danger" : q.is_temporary ? "warn" : "neutral"}>
                    {q.validity_label}
                  </Badge>
                </div>
              </div>

              <div className="row">
                <small className="muted">Posée le {formatDate(q.created_at)}</small>
                {q.reroute_count > 0 ? (
                  <small className="muted">
                    · Affinée après {q.reroute_count} redirection{q.reroute_count > 1 ? "s" : ""}
                  </small>
                ) : null}
                {q.final_referent_name ? (
                  <small>
                    · Référent final : <strong>{q.final_referent_name}</strong>
                    {q.final_referent_department ? ` (${q.final_referent_department})` : ""}
                  </small>
                ) : null}
              </div>

              {q.resolution_notes ? (
                <blockquote className="resolution-quote stack-xs">
                  <small className="muted">
                    <strong>Compte-rendu libre du demandeur</strong>
                  </small>
                  <p className="mb-0">{q.resolution_notes}</p>
                  {q.resolution_links.length > 0 ? (
                    <ul className="clean-list">
                      {q.resolution_links.map((lnk) => (
                        <li key={lnk}>
                          <SafeLink href={lnk} />
                        </li>
                      ))}
                    </ul>
                  ) : null}
                  {q.resolution_attachment_ref ? (
                    <small className="muted">
                      Pièce jointe / référence :{" "}
                      <span className="mono">{q.resolution_attachment_ref}</span>
                    </small>
                  ) : null}
                </blockquote>
              ) : null}

              <div className="row-between">
                <div className="row">
                  <button
                    type="button"
                    className={q.my_vote === true ? "primary btn-sm" : "btn-sm"}
                    onClick={() => onVote(q.id, true)}
                  >
                    <Icon name="thumbs-up" size={13} />
                    <span>Utile ({q.usefulness_score})</span>
                  </button>
                  <button
                    type="button"
                    className={q.my_vote === false ? "danger btn-sm" : "btn-sm"}
                    onClick={() => onVote(q.id, false)}
                    aria-label="Marquer cette question comme pas utile"
                  >
                    <Icon name="thumbs-down" size={13} />
                    <span>Pas utile</span>
                  </button>
                </div>

                {q.final_referent_id && q.contact ? (
                  <button
                    type="button"
                    className="btn-sm"
                    onClick={() => setModalQuestion(q)}
                  >
                    <Icon name="messages" size={14} />
                    <span>
                      {recordedIds[q.id]
                        ? `Rouvrir le message (${q.final_referent_name ?? "référent"})`
                        : `Contacter ${q.final_referent_name ?? "le référent"}`}
                    </span>
                  </button>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}

      <ContactModal
        open={modalQuestion !== null}
        contact={modalQuestion?.contact ?? null}
        targetName={modalQuestion?.final_referent_name ?? "le référent"}
        onClose={() => setModalQuestion(null)}
        onConfirmChannel={(ch) => {
          if (modalQuestion) handleConfirmChannel(modalQuestion, ch);
        }}
      />
    </section>
  );
}
