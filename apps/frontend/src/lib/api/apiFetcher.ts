export class ApiError extends Error {
  status: number;
  payload?: unknown;
  code?: string;

  constructor(message: string, status: number, payload?: unknown, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
    this.code = code;
  }
}

// -----------------------------------------------------------
// Configuration Section
// -----------------------------------------------------------
// Server: BACKEND_URL (private env)
// Client: NEXT_PUBLIC_BACKEND_URL (public env)
const DEFAULT_API_BASE_URL =
  typeof window === "undefined"
    ? process.env.BACKEND_URL
    : process.env.NEXT_PUBLIC_BACKEND_URL;

const DEFAULT_LOGIN_PATH = "/en/login";
const DEFAULT_TIMEOUT_MS = 20_000;
// -----------------------------------------------------------

function getCookieValue(
  cookieHeaderOrDocumentCookie: string | undefined,
  name: string
): string {
  if (!cookieHeaderOrDocumentCookie) return "";
  const m = cookieHeaderOrDocumentCookie.match(
    new RegExp(`(?:^|;\\s*)${name}=([^;]+)`)
  );
  return m?.[1] ?? "";
}

function getClientCookieString(): string {
  if (typeof document === "undefined") return "";
  return document.cookie ?? "";
}

export async function apiFetch<T>(
  path: string,
  opts: RequestInit & {
    timeoutMs?: number;
    /**
     * Only triggers a browser redirect.
     * On the server, this does nothing (you should handle redirects in page.tsx via next/navigation).
     */
    redirectOnAuthError?: boolean;
    /**
     * Override API base URL (useful in tests, edge cases, or if you want per-call routing).
     */
    baseUrl?: string;
    /**
     * Where to send users on 401/403 in the browser.
     */
    loginPath?: string;
    /**
     * Server-side cookie forwarding convenience.
     * If provided, it will be merged into headers.cookie (unless you already set it).
     */
    cookie?: string;
    /**
     * CSRF token override (server-side or special flows).
     * If not provided, we try to read csrftoken from:
     * - cookie option (server)
     * - document.cookie (client)
     */
    csrfToken?: string;
  } = {}
): Promise<T> {
  const {
    timeoutMs = DEFAULT_TIMEOUT_MS,
    redirectOnAuthError = true,
    baseUrl = DEFAULT_API_BASE_URL,
    loginPath = DEFAULT_LOGIN_PATH,
    cookie,
    csrfToken,
    ...init
  } = opts;

  if (!baseUrl) {
    throw new Error(
      "api_base_url_missing: set BACKEND_URL (server) and NEXT_PUBLIC_BACKEND_URL (client)"
    );
  }

  const url = `${baseUrl}${path}`;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const headers = new Headers(init.headers ?? {});

    if (cookie && !headers.has("cookie")) {
      headers.set("cookie", cookie);
    }

    const isFormData =
      typeof FormData !== "undefined" && init.body instanceof FormData;
    if (!headers.has("Content-Type") && init.body && !isFormData) {
      headers.set("Content-Type", "application/json");
    }

    const method = (init.method ?? "GET").toUpperCase();
    const isUnsafe = ["POST", "PUT", "PATCH", "DELETE"].includes(method);

    if (isUnsafe) {
      const cookieSource = cookie ?? getClientCookieString();
      const token = csrfToken || getCookieValue(cookieSource, "csrftoken");
      if (token) headers.set("X-CSRFToken", token);
    }

    const res = await fetch(url, {
      ...init,
      headers,
      credentials: "include",
      signal: controller.signal,
      cache: init.cache ?? "no-store",
    });

    if (res.status === 204) return null as T;

    const contentType = res.headers.get("content-type") ?? "";
    const isJson = contentType.includes("application/json");
    const payload = isJson
      ? await res.json().catch(() => null)
      : await res.text().catch(() => "");

    if (!res.ok) {
      if (
        redirectOnAuthError &&
        (res.status === 401 || res.status === 403) &&
        typeof window !== "undefined"
      ) {
        const next = window.location.pathname + window.location.search;
        window.location.href = `${loginPath}?next=${encodeURIComponent(next)}`;
      }

      const message =
        typeof payload === "string"
          ? payload || "request_failed"
          : payload?.detail ||
            payload?.message ||
            payload?.error ||
            "request_failed";

      throw new ApiError(message, res.status, payload);
    }

    return payload as T;
  } catch (err: unknown) {
    const isAbort =
      err instanceof DOMException
        ? err.name === "AbortError"
        : typeof err === "object" && err !== null && "name" in err && (err as { name?: string }).name === "AbortError";

    if (isAbort) {
      throw new ApiError("request_timeout", 408);
    }
    throw err;
  } finally {
    clearTimeout(timeout);
  }
}
