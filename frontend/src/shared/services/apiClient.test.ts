import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  apiRequest,
  buildApiUrl,
  getErrorMessage,
  getStoredDevUserId,
  setStoredDevUserId,
} from "./apiClient";

describe("apiClient", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("stocke, relit et efface l'identifiant dev dans localStorage", () => {
    expect(getStoredDevUserId()).toBeNull();
    setStoredDevUserId("abc-123");
    expect(getStoredDevUserId()).toBe("abc-123");
    setStoredDevUserId(null);
    expect(getStoredDevUserId()).toBeNull();
  });

  it("retombe sur null quand localStorage est bloqué", () => {
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("QuotaExceededError");
    });
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("SecurityError");
    });
    setStoredDevUserId("abc-123");
    expect(getStoredDevUserId()).toBeNull();
  });

  it("lève ApiError structurée sur réponse non-OK", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 403,
        json: () => Promise.resolve({ error: { code: "forbidden", message: "Accès refusé" } }),
      }),
    );
    await expect(apiRequest("/search/ask")).rejects.toThrow(ApiError);
    await expect(apiRequest("/search/ask")).rejects.toMatchObject({
      status: 403,
      code: "forbidden",
      message: "Accès refusé",
    });
  });

  it("retourne le JSON et transmet X-Dev-User-Id et les paramètres query", async () => {
    setStoredDevUserId("user-42");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ status: "ok" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const data = await apiRequest<{ status: string }>("/health", {
      query: { status: "open", empty: "", ignored: null },
    });
    expect(data.status).toBe("ok");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/health?status=open",
      expect.objectContaining({
        method: "GET",
        credentials: "include",
        headers: expect.objectContaining({
          Accept: "application/json",
          "X-Dev-User-Id": "user-42",
        }),
      }),
    );
  });

  it("gère 204 No Content et getErrorMessage", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 204,
      }),
    );
    expect(await apiRequest<undefined>("/noop", { method: "DELETE" })).toBeUndefined();
    expect(getErrorMessage(new Error("Boom"))).toBe("Boom");
    expect(getErrorMessage("non-error")).toBe("Une erreur inattendue est survenue.");
  });

  it("préfixe correctement les URLs API selon BASE_URL (racine ou sous-chemin)", () => {
    expect(buildApiUrl("/health", "/")).toBe("/api/v1/health");
    expect(buildApiUrl("health", undefined)).toBe("/api/v1/health");
    expect(buildApiUrl("/health", "/apix/")).toBe("/apix/api/v1/health");
    expect(buildApiUrl("/search/ask", "/demo/apix")).toBe("/demo/apix/api/v1/search/ask");
  });
});
