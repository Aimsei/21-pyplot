import { useState } from "react";
import { Badge } from "../../../shared/components/Badge";
import { ContactPanel } from "../../../shared/components/ContactPanel";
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

export function SimilarQuestionsList({
  questions,
  onVote,
  onContactReferent,
}: SimilarQuestionsListProps) {
  const [openContactId, setOpenContactId] = useState<string | null>(null);

  return (
    <section aria-labelledby="similar-questions-heading" className="stack">
      <div className="row-between">
        <h2 id="similar-questions-heading">
          1. Questions similaires passées ({questions.length})
        </h2>
        <small className="muted">
          Vérifiez d&apos;abord si une question proche ou un compte-rendu répond déjà à votre besoin.
        </small>
      </div>

      {questions.length === 0 ? (
        <p className="card-muted muted">
          Aucune question passée suffisamment proche. Consultez les experts recommandés ci-dessous.
        </p>
      ) : (
        questions.map((q) => (
          <article key={q.id} className="card stack">
            <div className="row-between">
              <h3>{q.question_text}</h3>
              <div className="row">
                <Badge tone="info">Similarité {formatPercent(q.similarity_score)}</Badge>
                {q.visibility === "restricted" ? (
                  <Badge tone="danger">
                    Restreinte
                    {q.allowed_group_codes.length > 0
                      ? ` (${q.allowed_group_codes.join(", ")})`
                      : ""}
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
              <small className="muted">· Score d&apos;utilité : {q.usefulness_score}</small>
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
              <div className="card-muted">
                <strong>Compte-rendu libre du demandeur :</strong>
                <p style={{ marginTop: "0.25rem", marginBottom: 0 }}>{q.resolution_notes}</p>
                {q.resolution_links.length > 0 ? (
                  <ul style={{ margin: "0.35rem 0 0 1.2rem", padding: 0 }}>
                    {q.resolution_links.map((lnk) => (
                      <li key={lnk}>
                        <span className="mono">{lnk}</span>
                      </li>
                    ))}
                  </ul>
                ) : null}
                {q.resolution_attachment_ref ? (
                  <small className="muted">
                    Pièce jointe / référence : <span className="mono">{q.resolution_attachment_ref}</span>
                  </small>
                ) : null}
              </div>
            ) : null}

            <div className="row-between">
              <div className="row">
                <button
                  type="button"
                  className={q.my_vote === true ? "primary" : undefined}
                  onClick={() => onVote(q.id, true)}
                >
                  Utile ({q.usefulness_score})
                </button>
                <button
                  type="button"
                  className={q.my_vote === false ? "danger" : undefined}
                  onClick={() => onVote(q.id, false)}
                >
                  Pas utile
                </button>
              </div>

              {q.final_referent_id && q.contact ? (
                <button
                  type="button"
                  onClick={() => setOpenContactId(openContactId === q.id ? null : q.id)}
                >
                  {openContactId === q.id
                    ? "Fermer le message"
                    : `Contacter ${q.final_referent_name ?? "le référent"}`}
                </button>
              ) : null}
            </div>

            {openContactId === q.id && q.final_referent_id && q.contact ? (
              <ContactPanel
                contact={q.contact}
                title={`Contacter directement ${q.final_referent_name ?? "le référent"}`}
                onSelectChannel={(ch) => {
                  if (q.final_referent_id) {
                    onContactReferent(q.id, q.final_referent_id, ch);
                  }
                }}
              />
            ) : null}
          </article>
        ))
      )}
    </section>
  );
}
