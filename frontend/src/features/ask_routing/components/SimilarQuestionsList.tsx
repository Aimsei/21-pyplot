import { useState } from "react";
import { Badge } from "../../../shared/components/Badge";
import { ContactModal } from "../../../shared/components/ContactModal";
import { Icon } from "../../../shared/components/Icon";
import { SafeLink } from "../../../shared/components/SafeLink";
import { formatDate, questionStatusLabel } from "../../../shared/services/formatters";
import type { MessagingChannel, SimilarQuestion } from "../../../shared/types/api";

interface SimilarQuestionsListProps {
  questions: SimilarQuestion[];
  onVote: (questionId: string, isUseful: boolean) => void;
  onContactReferent: (questionId: string, referentId: string, channel: MessagingChannel) => void;
}

const DEFAULT_VISIBLE_COUNT = 2;

/**
 * Bandeau compact « Questions similaires passées » (top 2 visibles par défaut).
 */
export function SimilarQuestionsList({
  questions,
  onVote,
  onContactReferent,
}: SimilarQuestionsListProps) {
  const [expanded, setExpanded] = useState(false);
  const [modalQuestion, setModalQuestion] = useState<SimilarQuestion | null>(null);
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
            Questions déjà posées ({questions.length})
          </h2>
          <small className="muted">
            Une réponse existe peut-être déjà ci-dessous.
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
              ? "Réduire"
              : `Voir ${hiddenCount} autre${hiddenCount > 1 ? "s" : ""}`}
          </button>
        ) : null}
      </div>

      <div className="stack-sm">
        {visible.map((q) => (
          <article key={q.id} className="similar-card stack-sm">
            <div className="row-between-top">
              <h3>{q.question_text}</h3>
              <div className="row">
                {q.visibility === "restricted" ? (
                  <Badge tone="danger">
                    <Icon name="lock" size={12} />
                    <span>Restreinte</span>
                  </Badge>
                ) : null}
                {q.is_private_ephemeral ? <Badge tone="warn">Privée</Badge> : null}
                <Badge tone={q.status === "resolved" ? "ok" : "neutral"}>
                  {questionStatusLabel(q.status)}
                </Badge>
                {q.is_expired ? <Badge tone="danger">Expirée</Badge> : null}
              </div>
            </div>

            <div className="row">
              <small className="muted">Posée le {formatDate(q.created_at)}</small>
              {q.final_referent_name ? (
                <small>
                  · Référent : <strong>{q.final_referent_name}</strong>
                  {q.final_referent_department ? ` (${q.final_referent_department})` : ""}
                </small>
              ) : null}
            </div>

            {q.resolution_notes ? (
              <blockquote className="resolution-quote stack-xs">
                <small className="muted">
                  <strong>Réponse partagée</strong>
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
                    Pièce jointe : <span className="mono">{q.resolution_attachment_ref}</span>
                  </small>
                ) : null}
              </blockquote>
            ) : null}

            <div className="row-between">
              <div className="row">
                <button
                  type="button"
                  aria-pressed={q.my_vote === true}
                  title={
                    q.my_vote === true
                      ? "Cliquer à nouveau pour retirer votre vote"
                      : "Marquer comme utile"
                  }
                  className={q.my_vote === true ? "primary btn-sm" : "btn-sm"}
                  onClick={() => onVote(q.id, true)}
                >
                  <Icon name="thumbs-up" size={13} />
                  <span>Utile ({q.usefulness_score})</span>
                </button>
                <button
                  type="button"
                  aria-pressed={q.my_vote === false}
                  title={
                    q.my_vote === false
                      ? "Cliquer à nouveau pour retirer votre vote"
                      : "Marquer comme pas utile"
                  }
                  className={q.my_vote === false ? "danger btn-sm" : "btn-sm"}
                  onClick={() => onVote(q.id, false)}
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
                      ? `Rouvrir le message`
                      : `Contacter ${q.final_referent_name ?? "le référent"}`}
                  </span>
                </button>
              ) : null}
            </div>
          </article>
        ))}
      </div>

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
