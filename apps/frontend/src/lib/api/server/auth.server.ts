import { apiFetch } from "@/lib/api/apiFetcher";
import { AuthConfigSchema, type AuthConfig } from "@/lib/api/schemas/auth";

export async function getAuthConfigServer(): Promise<AuthConfig> {
  
  const raw = await apiFetch<unknown>("/auth/config/", {
    method: "GET",


    cache: "no-store",

    // Prevent redirect loops if config endpoint is public
    redirectOnAuthError: false,
  });

  const parsed = AuthConfigSchema.safeParse(raw);
  if (!parsed.success) {
    // TODO: Add logging here
    // You can log parsed.error in server logs if you want
    throw new Error("config_parse_failed");
  }

  return parsed.data;
}
