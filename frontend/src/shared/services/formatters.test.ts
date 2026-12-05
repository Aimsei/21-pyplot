import { describe, expect, it } from "vitest";
import {
  formatPercent,
  questionStatusLabel,
  roleLabel,
  urgencyLabel,
  visibilityLabel,
} from "./formatters";

describe("formatters", () => {
  it("formats percentages cleanly", () => {
    expect(formatPercent(0.854)).toBe("85 %");
    expect(formatPercent(0.7)).toBe("70 %");
  });

  it("maps visibility, urgency, roles and question statuses to French labels", () => {
    expect(visibilityLabel("public")).toBe("Public");
    expect(visibilityLabel("summary_only")).toBe("Résumé seul");
    expect(visibilityLabel("restricted")).toBe("Restreint (ACL)");
    expect(urgencyLabel("critical")).toBe("Urgence critique");
    expect(roleLabel("intern")).toBe("Stagiaire");
    expect(questionStatusLabel("resolved")).toBe("Résolue");
    expect(questionStatusLabel("rerouted")).toBe("Redirigée");
  });
});
