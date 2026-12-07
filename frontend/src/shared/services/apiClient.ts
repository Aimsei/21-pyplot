/** Client HTTP générique vers `/api/v1` (gère X-Dev-User-Id et un préfixe Vite `BASE_URL`). */

const DEV_USER_STORAGE_KEY = "relations_dev_user_id";

export function normalizeBasePrefix(baseUrl: string | undefined): string {
  if (!baseUrl || baseUrl === "/") {
    return "";
  }
  const trimmed = baseUrl.replace(/\/+$/, "");
  return trimmed.startsWith("/") ? trimmed : `/${trimmed}`;
}

export function buildApiUrl(path: string, baseUrl: string | undefined = import.meta.env.BASE_URL): string {
  const prefix = normalizeBasePrefix(baseUrl);
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${prefix}/api/v1${normalizedPath}`;
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "api_error") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export function getStoredDevUserId(): string | null {
  try {
    return window.localStorage.getItem(DEV_USER_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredDevUserId(userId: string | null): void {
  try {
    if (userId) {
      window.localStorage.setItem(DEV_USER_STORAGE_KEY, userId);
    } else {
      window.localStorage.removeItem(DEV_USER_STORAGE_KEY);
    }
  } catch {
    // Ignore en cas de stockage bloqué
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  query?: Record<string, string | number | boolean | null | undefined>;
  signal?: AbortSignal;
  /** Override l'en-tête X-Dev-User-Id (uniquement utile en mode dev_local pour la double vue ACL). */
  devUserIdOverride?: string | null;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, query, signal, devUserIdOverride } = options;
  let url = `${import.meta.env.BASE_URL}api/v1${path.startsWith("/") ? path : `/${path}`}`;
  if (query) {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) {
      if (value !== null && value !== undefined && value !== "") {
        params.set(key, String(value));
      }
    }
    const qs = params.toString();
    if (qs) {
      url += `?${qs}`;
    }
  }

  const headers: Record<string, string> = {
    Accept: "application/json",
  };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const devUid = devUserIdOverride ?? getStoredDevUserId();
  if (devUid) {
    headers["X-Dev-User-Id"] = devUid;
  }

  const resp = await fetch(url, {
    method,
    headers,
    credentials: "include",
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal,
  });

  if (!resp.ok) {
    let message = `Erreur HTTP ${resp.status}`;
    let code = "http_error";
    try {
      const payload = (await resp.json()) as {
        error?: { message?: string; code?: string };
        detail?: string | { msg?: string }[];
      };
      if (payload.error?.message) {
        message = payload.error.message;
        code = payload.error.code ?? code;
      } else if (typeof payload.detail === "string") {
        message = payload.detail;
      } else if (Array.isArray(payload.detail) && payload.detail[0]?.msg) {
        message = payload.detail.map((d) => d.msg).join(" ; ");
      }
    } catch {
      // Garde le message HTTP par défaut
    }
    throw new ApiError(message, resp.status, code);
  }

  if (resp.status === 204) {
    return undefined as T;
  }
  return (await resp.json()) as T;
}

export function getErrorMessage(err: unknown): string {
  if (err instanceof Error) {
    return err.message;
  }
  return "Une erreur inattendue est survenue.";
}
