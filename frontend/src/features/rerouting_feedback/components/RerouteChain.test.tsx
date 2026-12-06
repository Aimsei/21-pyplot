import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { RerouteStep } from "../../../shared/types/api";
import { RerouteChain } from "./RerouteChain";

const sampleReroutes: RerouteStep[] = [
  {
    id: "r1",
    step_order: 1,
    from_user_id: "u1",
    from_user_name: "Karim Hadj",
    to_user_id: "u2",
    to_user_name: "Nadia Benali",
    redirected_by_name: null,
    reason: "géré côté PKI",
    created_at: "2026-01-01T10:00:00Z",
  },
  {
    id: "r2",
    step_order: 2,
    from_user_id: "u2",
    from_user_name: "Nadia Benali",
    to_user_id: "u3",
    to_user_name: "Julien Mercier",
    redirected_by_name: null,
    reason: "pilote HSM",
    created_at: "2026-01-01T11:00:00Z",
  },
];

describe("RerouteChain", () => {
  it("renders the stepper with all names and the saved rebounds badge", () => {
    render(
      <RerouteChain
        reroutes={sampleReroutes}
        finalReferentName="Julien Mercier"
        departmentByUserId={{ u1: "Infra", u2: "Cyber", u3: "PKI" }}
      />,
    );
    expect(screen.getByText("Karim Hadj")).toBeInTheDocument();
    expect(screen.getByText("Nadia Benali")).toBeInTheDocument();
    expect(screen.getByText("Julien Mercier")).toBeInTheDocument();
    // 3 étapes → 1 rebond économisé (steps.length - 2 = 1)
    expect(screen.getByText(/−1 rebond économisé/)).toBeInTheDocument();
  });

  it("renders nothing when there are no reroutes", () => {
    const { container } = render(<RerouteChain reroutes={[]} />);
    expect(container.firstChild).toBeNull();
  });
});
