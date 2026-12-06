import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../../../app/providers/AuthProvider";
import { useRuntimeConfig } from "../../../app/providers/RuntimeConfigProvider";
import { Alert } from "../../../shared/components/Alert";
import { Badge } from "../../../shared/components/Badge";
import { getErrorMessage } from "../../../shared/services/apiClient";
import { formatPercent } from "../../../shared/services/formatters";
import type { AskSearchResponse } from "../../../shared/types/api";
import { compareAclService } from "../services/compareAclService";

interface CompareColumn {
  userId: string;
  userName: string;
  groupCodes: string[];
  result: AskSearchResponse | null;
  error: string | null;
}

/**
 * Mode « Double Vue ACL » (split-screen) — réservé au mode dev_local.
 * Permet de comparer côte à côte les résultats de recherche pour 2 habilitations différentes.
 */
export function CompareAclPage() {
  const config = useRuntimeConfig();
  const { devUsers } = useAuth();

  const [query, setQuery] = useState(
    "Algorithmes de chiffrement résistants aux ordinateurs quantiques en Python",
  );
  const [leftUserId, setLeftUserId] = useState("");
  const [rightUserId, setRightUserId] = useState("");
  const [loading, setLoading] = useState(false);
  const [left, setLeft] = useState<CompareColumn | null>(null);
  const [right, setRight] = useState<CompareColumn | null>(null);

  useEffect(() => {
    if (devUsers.length < 2) return;
    if (!leftUserId) {
      const standardUser =
        devUsers.find((u) => u.group_codes.every((g) => g === "GRP_ALL")) ?? devUsers[0];
      if (standardUser) setLeftUserId(standardUser.id);
    }
    if (!rightUserId) {
      const clearedUser =
        devUsers.find((u) => u.group_codes.some((g) => g !== "GRP_ALL")) ?? devUsers[1];
      if (clearedUser) setRightUserId(clearedUser.id);
    }
  }, [devUsers, leftUserId, rightUserId]);

  const runCompare = useCallback(async () => {
    const q = query.trim();
    if (q.length < 2 || !leftUserId || !rightUserId) return;
    setLoading(true);
    setLeft(null);
    setRight(null);

    const leftUser = devUsers.find((u) => u.id === leftUserId);
    const rightUser = devUsers.find((u) => u.id === rightUserId);

    const [leftRes, rightRes] = await Promise.allSettled([
      compareAclService.searchAsUser(leftUserId, q),
      compareAclService.searchAsUser(rightUserId, q),
    ]);

    setLeft({
      userId: leftUserId,
      userName: leftUser?.full_name ?? leftUserId,
      groupCodes: leftUser?.group_codes ?? [],
      result: leftRes.status === "fulfilled" ? leftRes.value : null,
      error: leftRes.status === "rejected" ? getErrorMessage(leftRes.reason) : null,
    });
    setRight({
      userId: rightUserId,
      userName: rightUser?.full_name ?? rightUserId,
      groupCodes: rightUser?.group_codes ?? [],
      result: rightRes.status === "fulfilled" ? rightRes.value : null,
      error: rightRes.status === "rejected" ? getErrorMessage(rightRes.reason) : null,
    });
    setLoading(false);
  }, [query, leftUserId, rightUserId, devUsers]);

  // Sécurité : strictement masqué si auth_mode !== dev_local (après tous les hooks)
  if (config.auth_mode !== "dev_local") {
    return (
      <div className="stack">
        <Alert tone="error">
          La double vue ACL est réservée au mode <code>dev_local</code> (mode démo).
        </Alert>
      </div>
    );
  }

  const renderColumn = (col: CompareColumn | null) => {
    if (!col) return null;
    const hasExtendedClearance = col.groupCodes.some((g) => g !== "GRP_ALL");
    return (
      <div className="compare-acl-col">
        <div className="compare-acl-col-header">
          <div>
            <strong>{col.userName}</strong>
            <div className="row" style={{ marginTop: "2px" }}>
              {col.groupCodes.map((g) => (
                <Badge key={g} tone={g === "GRP_ALL" ? "neutral" : "info"}>
                  {g}
                </Badge>
              ))}
            </div>
          </div>
          <Badge tone={hasExtendedClearance ? "ok" : "warn"}>
            {hasExtendedClearance ? "Habilitation étendue" : "Standard"}
          </Badge>
        </div>

        {col.error ? <Alert tone="error">{col.error}</Alert> : null}

        {col.result ? (
          <div className="stack">
            <small className="muted">
              {col.result.experts.length} expert(s) · {col.result.similar_questions.length} question(s)
              similaire(s)
            </small>
            {col.result.experts.length > 0 ? (
              <div className="stack">
                <strong>Experts :</strong>
                {col.result.experts.slice(0, 5).map((ex, idx) => (
                  <div key={ex.user_id} className="card-muted" style={{ marginBottom: 0 }}>
                    <div className="row-between">
                      <strong>
                        #{idx + 1} {ex.full_name}
                      </strong>
                      <Badge tone="info">{formatPercent(ex.score)}</Badge>
                    </div>
                    <small className="muted">
                      {ex.department_name} · {ex.job_title ?? "—"}
                    </small>
                    {ex.evidence.length > 0 ? (
                      <div className="row" style={{ marginTop: "4px", gap: "4px" }}>
                        {ex.evidence.slice(0, 2).map((ev, eIdx) => (
                          <Badge
                            key={`${ev.source}-${ev.label}-${eIdx}`}
                            tone={ev.visibility === "restricted" ? "danger" : "neutral"}
                          >
                            {ev.label}
                          </Badge>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted">Aucun expert trouvé.</p>
            )}
            {col.result.similar_questions.length > 0 ? (
              <div className="stack">
                <strong>Questions similaires :</strong>
                {col.result.similar_questions.slice(0, 3).map((sq) => (
                  <div key={sq.id} className="card-muted" style={{ marginBottom: 0 }}>
                    <small>{sq.question_text}</small>
                    <div className="row">
                      <Badge tone="neutral">{formatPercent(sq.ranking_score)}</Badge>
                      <Badge tone={sq.status === "resolved" ? "ok" : "warn"}>{sq.status}</Badge>
                    </div>
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    );
  };

  return (
    <div className="stack">
      <header>
        <h1>⚖ Comparer 2 habilitations (Double Vue ACL)</h1>
        <p className="muted">
          Vue scindée côte à côte partageant une seule recherche. Prouve visuellement la non-fuite
          ACL : un utilisateur <code>GRP_ALL</code> ne voit pas les projets restreints.
        </p>
      </header>

      <div className="card stack">
        <label className="field">
          <span>Recherche partagée</span>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Saisissez votre requête…"
          />
        </label>
        <div className="grid-2">
          <label className="field">
            <span>Colonne gauche (ex. non habilitée)</span>
            <select value={leftUserId} onChange={(e) => setLeftUserId(e.target.value)}>
              <option value="">Choisir un utilisateur…</option>
              {devUsers.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.full_name} — [{u.group_codes.join(", ")}]
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Colonne droite (ex. habilitée)</span>
            <select value={rightUserId} onChange={(e) => setRightUserId(e.target.value)}>
              <option value="">Choisir un utilisateur…</option>
              {devUsers.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.full_name} — [{u.group_codes.join(", ")}]
                </option>
              ))}
            </select>
          </label>
        </div>
        <button
          type="button"
          className="primary"
          disabled={loading || !leftUserId || !rightUserId || query.trim().length < 2}
          onClick={() => void runCompare()}
        >
          {loading ? "Comparaison en cours…" : "Lancer la comparaison"}
        </button>
      </div>

      <div className="compare-acl-grid">
        {renderColumn(left)}
        {renderColumn(right)}
      </div>
    </div>
  );
}
