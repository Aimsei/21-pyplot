import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ExpertRecommendation } from "../../../shared/types/api";
import { ExpertCard } from "./ExpertCard";

const sampleExpert: ExpertRecommendation = {
  user_id: "u-1",
  full_name: "Nadia Benali",
  email: "nadia.benali@demo.local",
  role: "expert",
  hierarchy_level: 3,
  department_id: "d-1",
  department_name: "Cybersécurité & Cryptographie",
  job_description_id: "j-1",
  job_title: "Architecte Cryptographie & PKI",
  is_volunteer_reviewer: true,
  score: 0.62,
  breakdown: {
    final_score: 0.62,
    hybrid_score: 0.81,
    initiatives_score: 0.85,
    skills_score: 0.9,
    job_description_score: 0.5,
    weighted_initiatives: 0.425,
    weighted_skills: 0.315,
    weighted_job_description: 0.075,
    rerouting_bonus: 0.15,
    freshness_factor: 0.99,
    smoothing_factor: 0.54,
    hierarchy_factor: 1.0,
    formula_summary: "(0.810 + +0.150) × fraîcheur 0.99 × lissage 0.54 = 0.620",
  },
  shield: {
    load_7d: 6,
    weekly_quota_max: 5,
    load_ratio: 1.2,
    is_heavily_solicited: true,
    effective_availability: "open",
    focus_until: null,
    load_multiplier: 0.54,
    availability_multiplier: 1.0,
    combined_multiplier: 0.54,
    badges: ["Disponible", "Très sollicité cette semaine"],
  },
  urgency_check: { allowed: true, level: "normal", reason: null },
  evidence: [
    {
      source: "skill",
      label: "Infrastructure à Clés Publiques (PKI)",
      detail: "Niveau 5/5 · Validée",
      score: 0.9,
      vector_score: 0.88,
      lexical_score: 0.92,
      entity_id: "s-1",
      status: null,
      visibility: null,
    },
    {
      source: "rerouting",
      label: "Référente finale redirigée",
      detail: null,
      score: 0.15,
      vector_score: null,
      lexical_score: null,
      entity_id: null,
      status: null,
      visibility: null,
    },
  ],
  contact: {
    subject: "Mise en relation : PKI",
    message: "Bonjour Nadia,",
    default_channel: "teams",
    links: [{ channel: "copy", label: "Copier le message", url: null, is_copy_only: true }],
  },
};

describe("ExpertCard", () => {
  it("displays simple readable reasons without scores, rerouting, ranks or white-box breakdown", () => {
    render(
      <ExpertCard
        expert={sampleExpert}
        isContactOpen={false}
        isSolicitationSaved={false}
        onRequestContact={vi.fn()}
        onToggleContact={vi.fn()}
      />,
    );
    expect(screen.getByText("Nadia Benali")).toBeInTheDocument();
    expect(screen.getByText("Très sollicité cette semaine")).toBeInTheDocument();
    expect(screen.getByText("Infrastructure à Clés Publiques (PKI)")).toBeInTheDocument();
    expect(screen.queryByText(/Référente finale redirigée/)).not.toBeInTheDocument();
    expect(screen.queryByText(/90 %/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Comprendre le classement/)).not.toBeInTheDocument();
    expect(screen.queryByText(/#1/)).not.toBeInTheDocument();
  });

  it("disables contact button when urgency matrix rejects target or while sending", () => {
    const { rerender } = render(
      <ExpertCard
        expert={{
          ...sampleExpert,
          urgency_check: {
            allowed: false,
            level: "high",
            reason: "Écart hiérarchique trop élevé",
          },
        }}
        isContactOpen={false}
        isSolicitationSaved={false}
        onRequestContact={vi.fn()}
        onToggleContact={vi.fn()}
      />,
    );
    expect(screen.getByText(/Écart hiérarchique trop élevé/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Mettre en relation/ })).toBeDisabled();

    rerender(
      <ExpertCard
        expert={sampleExpert}
        isContactOpen={false}
        isContacting={true}
        isSolicitationSaved={false}
        onRequestContact={vi.fn()}
        onToggleContact={vi.fn()}
      />,
    );
    expect(screen.getByRole("button", { name: /Préparation/ })).toBeDisabled();
  });
});
