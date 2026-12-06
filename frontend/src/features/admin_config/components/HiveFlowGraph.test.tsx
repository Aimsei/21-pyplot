import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { HiveFlowGraph } from "./HiveFlowGraph";

describe("HiveFlowGraph", () => {
  it("renders dynamic department nodes, interactive selection, silos, topic filter and CSV export", () => {
    const flows = [
      {
        period_week: "2026-W49",
        source_department_name: "Cybersécurité & Cryptographie",
        target_department_name: "Systèmes Embarqués & Avionique",
        skill_name: "Infrastructure à Clés Publiques (PKI)",
        solicitation_count: 4,
        resolved_count: 3,
        rerouted_count: 1,
      },
      {
        period_week: "2026-W49",
        source_department_name: "IA Frugale & Data Industrielle",
        target_department_name: "Cybersécurité & Cryptographie",
        skill_name: "Audit SBOM CycloneDX",
        solicitation_count: 2,
        resolved_count: 1,
        rerouted_count: 0,
      },
    ];

    const { container } = render(
      <HiveFlowGraph
        flows={flows}
        departmentNames={[
          "Cybersécurité & Cryptographie",
          "Systèmes Embarqués & Avionique",
          "IA Frugale & Data Industrielle",
          "Qualité & Conformité",
        ]}
      />,
    );

    // 4 services (dont 1 sans échange sur ce filtre)
    expect(container.querySelectorAll(".hive-hex")).toHaveLength(4);
    expect(container.querySelectorAll(".hive-hex-silo")).toHaveLength(1);
    expect(screen.getByText("Services sans échange (1)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Exporter en CSV \(2\)/ })).toBeInTheDocument();

    // Sélection interactive d'un service
    const cyberNode = screen.getByRole("button", { name: /Cybersécurité & Cryptographie/ });
    fireEvent.click(cyberNode);
    expect(cyberNode).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("Principaux services partenaires")).toBeInTheDocument();

    // Filtrage dynamique par sujet
    const select = screen.getByLabelText("Filtrer par sujet");
    fireEvent.change(select, { target: { value: "Infrastructure à Clés Publiques (PKI)" } });
    expect(container.querySelectorAll(".hive-hex-silo")).toHaveLength(2);
    expect(screen.getByRole("button", { name: /Exporter en CSV \(1\)/ })).toBeInTheDocument();
  });
});
