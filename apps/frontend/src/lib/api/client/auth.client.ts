import { apiFetch } from "@/lib/api/apiFetcher";
import { AuthConfigSchema, type AuthConfig } from "@/lib/api/schemas/auth";

export async function getAuthConfigClient(authConfigUrl = "/auth/config/"): Promise<AuthConfig> {
  const raw = await apiFetch<unknown>(authConfigUrl, {
    method: "GET",
    cache: "no-store",
    redirectOnAuthError: false, // config endpoint should usually be public
  });

  return AuthConfigSchema.parse(raw);
}

export async function logoutClient(): Promise<void> {
  await apiFetch("/auth/session/logout/", {
    method: "POST",
    cache: "no-store",
    redirectOnAuthError: false,
  });
}
