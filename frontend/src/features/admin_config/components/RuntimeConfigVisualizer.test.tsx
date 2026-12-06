import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ActiveConfig, PublicRuntimeConfig } from "../../../shared/types/api";
import { RuntimeConfigVisualizer } from "./RuntimeConfigVisualizer";

const mockPublicConfig: PublicRuntimeConfig = {
  app_title: "Apix",
  app_version: "0.1.0",
  embedding_provider: "fastembed",
  embedding_dimension: 384,
  organization_name: "Org Test",
  default_locale: "fr",
  auth_mode: "dev_local",
  allowed_visibility_levels: ["public", "summary_only", "restricted"],
  manager_validation_required: true,
  require_archive_reason: true,
  duplicate_threshold: 0.85,
  synergy_threshold: 0.7,
  status_labels: {
    idea: "Idée",
    pending_validation: "En attente",
    scoping: "Cadrage",
    in_progress: "En cours",
    deployed: "Déployé",
    archived: "Archivé",
  },
  critical_friend_enabled: true,
  default_weekly_quota: 5,
  high_load_badge_ratio: 0.8,
  focus_default_duration_days: 5,
  focus_cooldown_days: 7,
  focus_max_duration_days_by_role: {
    intern: 3,
    employee: 7,
    expert: 10,
    manager: 14,
    director: 14,
    admin: 14,
  },
  urgency_enabled: true,
  urgency_levels: ["normal", "high", "critical"],
  require_reason_for_critical: true,
  default_temporary_question_ttl_days: 30,
  enabled_messaging_channels: ["copy", "teams"],
  default_messaging_channel: "teams",
  solicitation_nominative_ttl_days: 30,
  scoring_source_weights: { initiatives: 0.5, skills: 0.35, job_description: 0.15 },
};

vi.mock("../../../app/providers/RuntimeConfigProvider", () => ({
  useRuntimeConfig: () => mockPublicConfig,
}));

describe("RuntimeConfigVisualizer", () => {
  it("reads urgency rules and scoring weights dynamically from activeConfig.runtime", () => {
    const activeConfig: ActiveConfig = {
      runtime_config_hash: "abc123",
      build: {},
      runtime: {
        urgency: {
          role_rules: {
            intern: { allowed_levels: ["normal", "high"], max_target_hierarchy_delta: 1 },
            employee: {
              allowed_levels: ["normal", "high", "critical"],
              max_target_hierarchy_delta: 2,
            },
            expert: {
              allowed_levels: ["normal", "high", "critical"],
              max_target_hierarchy_delta: 3,
            },
            manager: {
              allowed_levels: ["normal", "high", "critical"],
              max_target_hierarchy_delta: 4,
            },
            director: {
              allowed_levels: ["normal", "high", "critical"],
              max_target_hierarchy_delta: 6,
            },
            admin: {
              allowed_levels: ["normal", "high", "critical"],
              max_target_hierarchy_delta: 6,
            },
          },
        },
        scoring: {
          hybrid_weights: { vector: 0.72, lexical: 0.28 },
          source_weights: { initiatives: 0.45, skills: 0.4, job_description: 0.15 },
        },
        compliance: {
          expose_individual_rankings: false,
        },
      },
    };

    render(<RuntimeConfigVisualizer activeConfig={activeConfig} />);

    // Pondérations dynamiques (différentes des défauts 65/35 et 50/35/15)
    expect(screen.getByText("72 %")).toBeInTheDocument();
    expect(screen.getByText("28 %")).toBeInTheDocument();
    expect(screen.getByText("45 %")).toBeInTheDocument();
    expect(screen.getByText("40 %")).toBeInTheDocument();

    // Cooldown Focus affiché
    expect(screen.getByText("Cooldown Focus")).toBeInTheDocument();

    // Stagiaire : normal ✓, high ✓, critical ✕, écart +1
    const internRow = screen.getByText("Stagiaire", { selector: "td" }).closest("tr");
    expect(internRow).not.toBeNull();
    if (internRow) {
      expect(within(internRow).getAllByLabelText("Autorisé")).toHaveLength(2);
      expect(within(internRow).getAllByLabelText("Refusé")).toHaveLength(1);
      expect(within(internRow).getByText("+1")).toBeInTheDocument();
    }
  });
});
