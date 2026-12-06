import { Fragment } from "react";
import { Badge } from "../../../shared/components/Badge";
import { formatDate } from "../../../shared/services/formatters";
import type { RerouteStep } from "../../../shared/types/api";

interface RerouteChainProps {
  reroutes: RerouteStep[];
  /** Nom du référent final (dernier de la chaîne). */
  finalReferentName?: string | null;
  /** Département de chaque étape (optionnel, via mapping). */
  departmentByUserId?: Record<string, string>;
}

function initials(name: string): string {
  return name
    .split(/\s+/)
    .map((p) => p[0] ?? "")
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

/**
 * Stepper horizontal connecté affichant la chaîne de rerouting multi-sauts
 * avec avatars hexagonaux et badge « rebonds économisés ».
 */
export function RerouteChain({
  reroutes,
  finalReferentName,
  departmentByUserId,
}: RerouteChainProps) {
  if (reroutes.length === 0) return null;

  // Construit la séquence complète : initial → reroutes → final
  const steps: { name: string; dept?: string; reason?: string | null; isFinal?: boolean }[] = [];

  const firstFrom = reroutes[0]?.from_user_name;
  const firstFromId = reroutes[0]?.from_user_id;
  if (firstFrom) {
    steps.push({
      name: firstFrom,
      dept: firstFromId ? departmentByUserId?.[firstFromId] : undefined,
    });
  }

  for (const step of reroutes) {
    steps.push({
      name: step.to_user_name,
      dept: step.to_user_id ? departmentByUserId?.[step.to_user_id] : undefined,
      reason: step.reason,
    });
  }

  const lastStep = steps[steps.length - 1];
  if (finalReferentName && lastStep && lastStep.name !== finalReferentName) {
    steps.push({ name: finalReferentName, isFinal: true });
  } else if (lastStep) {
    lastStep.isFinal = true;
  }

  const savedRebounds = Math.max(0, steps.length - 2);

  return (
    <div className="card-muted stack">
      <strong>Parcours de la question (chaîne de rerouting) :</strong>
      <div className="reroute-chain" role="list" aria-label="Chaîne de redirection">
        {steps.map((step, idx) => {
          const next = steps[idx + 1];
          return (
            <Fragment key={`${step.name}-${idx}`}>
              <div className="reroute-step" role="listitem">
                <span className="avatar-hex avatar-hex-sm" aria-hidden="true">
                  {initials(step.name)}
                </span>
                <span className="reroute-step-name">{step.name}</span>
                {step.dept ? <span className="reroute-step-dept">{step.dept}</span> : null}
                {step.isFinal ? (
                  <span className="reroute-final-check" aria-label="Référent final">
                    ✓
                  </span>
                ) : null}
              </div>
              {next ? (
                <div className="reroute-arrow" aria-hidden="true">
                  <span className="reroute-arrow-line">──▶</span>
                  {next.reason ? <span>« {next.reason} »</span> : null}
                </div>
              ) : null}
            </Fragment>
          );
        })}
      </div>
      <div className="reroute-saved-badge">
        <Badge tone="ok">
          {savedRebounds > 0
            ? `−${savedRebounds} rebond${savedRebounds > 1 ? "s" : ""} économisé${savedRebounds > 1 ? "s" : ""} pour le prochain collègue`
            : "1 redirection mémorisée pour le prochain collègue"}
        </Badge>
      </div>
      <small className="muted">
        {reroutes.map((r) => formatDate(r.created_at)).join(" · ")}
      </small>
    </div>
  );
}
