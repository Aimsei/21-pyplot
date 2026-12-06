import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { HexGauge } from "./HexGauge";

describe("HexGauge", () => {
  it("renders 5 cells with the right number filled for score 0.62", () => {
    render(<HexGauge score={0.62} label="" />);
    const gauge = screen.getByRole("img");
    expect(gauge).toHaveAttribute("aria-label", expect.stringContaining("0.620"));
    // 0.62 * 5 = 3.1 → arrondi à 3 cellules remplies
    const cells = gauge.querySelectorAll(".hex-gauge-cell");
    expect(cells).toHaveLength(5);
    const filled = gauge.querySelectorAll(".hex-gauge-cell-filled");
    expect(filled).toHaveLength(3);
  });

  it("shows 'Très pertinent' for score >= 0.85", () => {
    render(<HexGauge score={0.9} label="" />);
    expect(screen.getByText("Très pertinent")).toBeInTheDocument();
  });
});
