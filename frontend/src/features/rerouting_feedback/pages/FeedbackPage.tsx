import { useAuth } from "../../../app/providers/AuthProvider";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import {
  formatDate,
  questionStatusLabel,
  urgencyLabel,
} from "../../../shared/services/formatters";
import { QuestionFeedbackCard } from "../components/QuestionFeedbackCard";
import { useFeedback } from "../hooks/useFeedback";

export function FeedbackPage() {
  const { user } = useAuth();
  const config = useRuntimeConfig();
  const fb = useFeedback();

  if (!user) return null;

  return (
    <div className="stack">
      <header>
        <h1>Mes mises en relation &amp; Rerouting</h1>
        <p className="muted">
          Clôturez vos questions (compte-rendu libre réservé au demandeur), évaluez leur utilité ou
          redirigez vers le bon référent. Les identifiants nominatifs des sollicitations sont
          anonymisés après {config.solicitation_nominative_ttl_days} jours glissants (RGPD/CSE).
        </p>
      </header>

      <div className="tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={fb.tab === "mine"}
          onClick={() => fb.setTab("mine")}
        >
          Mes questions posées ({fb.myQuestions.length})
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={fb.tab === "targeted"}
          onClick={() => fb.setTab("targeted")}
        >
          Questions qui me sont adressées ({fb.targetedQuestions.length})
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={fb.tab === "solicitations"}
          onClick={() => fb.setTab("solicitations")}
        >
          Historique sollicitations ({fb.solicitations.length})
        </button>
      </div>

      {fb.error ? <Alert tone="error">{fb.error}</Alert> : null}
      {fb.notice ? <Alert tone="ok">{fb.notice}</Alert> : null}

      {fb.loading ? (
        <p className="muted">Chargement…</p>
      ) : fb.tab === "mine" ? (
        fb.myQuestions.length === 0 ? (
          <p className="card-muted muted">Vous n&apos;avez pas encore posé de question.</p>
        ) : (
          fb.myQuestions.map((q) => (
            <QuestionFeedbackCard
              key={q.id}
              question={q}
              detail={fb.detailsById[q.id]}
              isAuthor={q.author_id === user.id}
              canReroute={true}
              directory={fb.directory}
              onLoadDetail={(id) => void fb.loadDetail(id)}
              onVote={(id, val) => void fb.vote(id, val)}
              onResolve={(id, st, n, l, a) => void fb.resolve(id, st, n, l, a)}
              onReroute={(id, to, r) => void fb.reroute(id, to, r)}
            />
          ))
        )
      ) : fb.tab === "targeted" ? (
        fb.targetedQuestions.length === 0 ? (
          <p className="card-muted muted">Aucune question ne vous est actuellement assignée.</p>
        ) : (
          fb.targetedQuestions.map((q) => (
            <QuestionFeedbackCard
              key={q.id}
              question={q}
              detail={fb.detailsById[q.id]}
              isAuthor={q.author_id === user.id}
              canReroute={true}
              directory={fb.directory}
              onLoadDetail={(id) => void fb.loadDetail(id)}
              onVote={(id, val) => void fb.vote(id, val)}
              onResolve={(id, st, n, l, a) => void fb.resolve(id, st, n, l, a)}
              onReroute={(id, to, r) => void fb.reroute(id, to, r)}
            />
          ))
        )
      ) : (
        <div className="card table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Sens</th>
                <th>Interlocuteur</th>
                <th>Sujet</th>
                <th>Urgence</th>
                <th>Canal</th>
                <th>Statut</th>
                <th>Utile ?</th>
              </tr>
            </thead>
            <tbody>
              {fb.solicitations.map((sol) => (
                <tr key={sol.id}>
                  <td>{formatDate(sol.created_at)}</td>
                  <td>
                    <Badge tone={sol.direction === "sent" ? "info" : "neutral"}>
                      {sol.direction === "sent" ? "Envoyée" : "Reçue"}
                    </Badge>
                  </td>
                  <td>
                    {sol.direction === "sent"
                      ? (sol.target_name ?? "Anonymisé")
                      : (sol.requester_name ?? "Anonymisé")}
                  </td>
                  <td>{sol.question_text ?? "Mise en relation directe"}</td>
                  <td>{urgencyLabel(sol.urgency_level)}</td>
                  <td className="mono">{sol.channel}</td>
                  <td>{questionStatusLabel(sol.status)}</td>
                  <td>
                    {sol.direction === "sent" ? (
                      <div className="row">
                        <button
                          type="button"
                          className={sol.was_useful === true ? "primary" : undefined}
                          onClick={() => void fb.rateSolicitation(sol.id, true)}
                        >
                          Oui
                        </button>
                        <button
                          type="button"
                          className={sol.was_useful === false ? "danger" : undefined}
                          onClick={() => void fb.rateSolicitation(sol.id, false)}
                        >
                          Non
                        </button>
                      </div>
                    ) : sol.was_useful === null ? (
                      "—"
                    ) : sol.was_useful ? (
                      "Oui"
                    ) : (
                      "Non"
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
