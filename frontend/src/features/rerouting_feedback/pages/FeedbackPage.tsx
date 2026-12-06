import { useEffect, useRef } from "react";
import { useAuth } from "../../../app/providers/AuthProvider";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import { SkeletonList } from "../../../shared/components/Skeleton";
import { useToast } from "../../../shared/components/ToastProvider";
import { handleTablistKeyDown } from "../../../shared/hooks/useTablistKeys";
import {
  formatDate,
  questionStatusLabel,
  urgencyLabel,
} from "../../../shared/services/formatters";
import { QuestionFeedbackCard } from "../components/QuestionFeedbackCard";
import { useFeedback, type FeedbackTab } from "../hooks/useFeedback";

const FEEDBACK_TABS: readonly FeedbackTab[] = ["mine", "targeted", "solicitations"];

export function FeedbackPage() {
  const { user } = useAuth();
  const config = useRuntimeConfig();
  const fb = useFeedback();
  const { push } = useToast();
  const lastNoticeRef = useRef<string | null>(null);

  useEffect(() => {
    if (fb.notice && fb.notice !== lastNoticeRef.current) {
      lastNoticeRef.current = fb.notice;
      push(fb.notice, "ok");
    } else if (!fb.notice) {
      lastNoticeRef.current = null;
    }
  }, [fb.notice, push]);

  if (!user) return null;

  const openMineCount = fb.myQuestions.filter((q) => q.status === "open").length;
  const targetedCount = fb.targetedQuestions.length;
  const resolvedCount = new Set(
    [...fb.myQuestions, ...fb.targetedQuestions]
      .filter((q) => q.status === "resolved")
      .map((q) => q.id),
  ).size;

  return (
    <div className="stack">
      <header className="page-header">
        <div>
          <h1>Mes échanges</h1>
          <p className="page-subtitle">
            Suivez vos questions, ajoutez un court résumé une fois résolues ou orientez un collègue
            vers la bonne personne.
          </p>
        </div>
      </header>

      <section className="grid-3" aria-label="Synthèse personnelle de vos échanges">
        <div className="card-kpi">
          <span className="card-kpi-label">Ouvertes à clôturer</span>
          <span className="card-kpi-value">{openMineCount}</span>
        </div>
        <div className="card-kpi">
          <span className="card-kpi-label">Qui me sont adressées</span>
          <span className="card-kpi-value">{targetedCount}</span>
        </div>
        <div className="card-kpi">
          <span className="card-kpi-label">Résolues</span>
          <span className="card-kpi-value">{resolvedCount}</span>
        </div>
      </section>

      <div
        className="tabs"
        role="tablist"
        aria-label="Vues des échanges"
        onKeyDown={(e) => handleTablistKeyDown(e, FEEDBACK_TABS, fb.tab, fb.setTab)}
      >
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
          Qui me sont adressées ({fb.targetedQuestions.length})
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={fb.tab === "solicitations"}
          onClick={() => fb.setTab("solicitations")}
        >
          Historique ({fb.solicitations.length})
        </button>
      </div>

      {fb.error ? <Alert tone="error">{fb.error}</Alert> : null}

      {fb.loading ? (
        <SkeletonList count={3} label="Chargement de vos échanges…" />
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
        <div className="stack-sm">
          <Alert tone="info">
            Les noms sont automatiquement anonymisés après{" "}
            <strong>{config.solicitation_nominative_ttl_days} jours</strong> (RGPD / CSE).
          </Alert>
          <div className="card card-compact table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Sens</th>
                  <th>Interlocuteur</th>
                  <th>Sujet</th>
                  <th>Priorité</th>
                  <th>Canal</th>
                  <th>Statut</th>
                  <th>Utile ?</th>
                </tr>
              </thead>
              <tbody>
                {fb.solicitations.map((sol) => (
                  <tr key={sol.id}>
                    <td className="mono">{formatDate(sol.created_at)}</td>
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
                            className={sol.was_useful === true ? "primary btn-sm" : "btn-sm"}
                            onClick={() => void fb.rateSolicitation(sol.id, true)}
                          >
                            Oui
                          </button>
                          <button
                            type="button"
                            className={sol.was_useful === false ? "danger btn-sm" : "btn-sm"}
                            onClick={() => void fb.rateSolicitation(sol.id, false)}
                          >
                            Non
                          </button>
                        </div>
                      ) : sol.was_useful === null ? (
                        "-"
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
        </div>
      )}
    </div>
  );
}
