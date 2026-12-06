import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { HiveFlowGraph } from "./HiveFlowGraph";

describe("HiveFlowGraph", () => {
  it("renders dynamic department nodes, real directed paths, silos and skill filters", () => {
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

    // 4 départements (dont 1 silo réel sans flux)
    expect(container.querySelectorAll(".hive-hex")).toHaveLength(4);
    expect(container.querySelectorAll(".hive-hex-silo")).toHaveLength(1);
    // 2 arcs orientés réels (aucun nom codé en dur ignoré)
    expect(screen.getByText(/2 lien\(s\) actif\(s\)/)).toBeInTheDocument();

    // Filtre compétence généré dynamiquement depuis les flux
    const pkiBtn = screen.getByRole("button", { name: "Infrastructure à Clés Publiques (PKI)" });
    fireEvent.click(pkiBtn);
    expect(screen.getByText(/1 lien\(s\) actif\(s\)/)).toBeInTheDocument();
    expect(container.querySelectorAll(".hive-hex-silo")).toHaveLength(2);
  });
});
