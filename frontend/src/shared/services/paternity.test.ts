import { describe, expect, it } from "vitest";
import { paternityCanonicalString, sha256Hex } from "./paternity";

describe("paternity SHA-256", () => {
  it("produces a deterministic 64-char hex fingerprint", async () => {
    const fp = await sha256Hex("test-input");
    expect(fp).toMatch(/^[0-9a-f]{64}$/);
    // Déterministe
    const fp2 = await sha256Hex("test-input");
    expect(fp2).toBe(fp);
  });

  it("produces different fingerprints for different inputs", async () => {
    const a = await sha256Hex("a");
    const b = await sha256Hex("b");
    expect(a).not.toBe(b);
  });

  it("builds the canonical string as id|created_by|created_at|title", () => {
    expect(paternityCanonicalString("id1", "user1", "2026-01-01", "Titre")).toBe(
      "id1|user1|2026-01-01|Titre",
    );
  });
});
