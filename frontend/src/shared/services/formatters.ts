/** Utilitaires purs de formatage (dates, scores, libellés de visibilité et urgence). */

import type { QuestionStatus, UrgencyLevel, UserRole, VisibilityLevel } from "../types/api";

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDateTimeUtc(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
  });
}

export function formatPercent(score: number): string {
  return `${Math.round(score * 100)} %`;
}

export function visibilityLabel(v: VisibilityLevel): string {
  switch (v) {
    case "public":
      return "Public";
    case "summary_only":
      return "Résumé seul";
    case "restricted":
      return "Restreint (ACL)";
  }
}

export function urgencyLabel(level: UrgencyLevel): string {
  switch (level) {
    case "normal":
      return "Normale";
    case "high":
      return "Prioritaire";
    case "critical":
      return "Urgence critique";
  }
}

export function roleLabel(role: UserRole): string {
  const map: Record<UserRole, string> = {
    intern: "Stagiaire",
    employee: "Collaborateur",
    expert: "Expert",
    manager: "Manager",
    director: "Directeur",
    admin: "Administrateur",
  };
  return map[role];
}

export function questionStatusLabel(status: QuestionStatus | string): string {
  switch (status) {
    case "open":
      return "Ouverte";
    case "sent":
      return "Envoyée";
    case "rerouted":
      return "Redirigée";
    case "resolved":
      return "Résolue";
    case "unresolved":
      return "Non résolue";
    case "unknown":
      return "Ne sait pas";
    default:
      return status;
  }
}

export function toDateInputValue(iso: string | null | undefined): string {
  if (!iso) return "";
  return iso.slice(0, 10);
}

export function addDaysDateInput(days: number): string {
  const d = new Date();
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}
