import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SimilarityRadar } from "./SimilarityRadar";

describe("SimilarityRadar", () => {
  it("renders probable duplicates and synergies separately with archive reason", () => {
    render(
      <SimilarityRadar
        loading={false}
        duplicateThreshold={0.85}
        synergyThreshold={0.7}
        onInspect={vi.fn()}
        similarity={{
          duplicate_threshold: 0.85,
          synergy_threshold: 0.7,
          duplicates: [
            {
              initiative_id: "i-1",
              title: "Chatbot LLM cloud SharePoint",
              public_summary: "Prototype abandonné.",
              status: "archived",
              status_label: "Archivé",
              archive_reason: "Non conforme ITAR",
              visibility: "public",
              department_name: "Data",
              created_by_name: "Valérie Renaud",
              created_at: "2026-06-01T10:00:00Z",
              similarity_score: 0.91,
              match_kind: "duplicate",
            },
          ],
          synergies: [
            {
              initiative_id: "i-2",
              title: "Indexation documentaire locale",
              public_summary: "Recherche hybride interne.",
              status: "in_progress",
              status_label: "En cours",
              archive_reason: null,
              visibility: "public",
              department_name: "Infra",
              created_by_name: "Karim Hadj",
              created_at: "2026-09-01T10:00:00Z",
              similarity_score: 0.76,
              match_kind: "synergy",
            },
          ],
        }}
      />,
    );

    expect(screen.getByText(/Doublons probables \(1\)/)).toBeInTheDocument();
    expect(screen.getByText(/Non conforme ITAR/)).toBeInTheDocument();
    expect(screen.getByText(/Synergies potentielles \(1\)/)).toBeInTheDocument();
    expect(screen.getByText("91 %")).toBeInTheDocument();
    expect(screen.getByText("76 %")).toBeInTheDocument();
  });
});
