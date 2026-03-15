"use client";

import * as React from "react";
import type { AuthConfig } from "@/lib/api/schemas/auth";
import { getAuthConfigClient } from "@/lib/api/client/auth.client";

type AuthConfigState = {
  config: AuthConfig | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
};

const AuthConfigContext = React.createContext<AuthConfigState | null>(null);

export function AuthConfigProvider({
  children,
  initialConfig,
  authConfigUrl = "/auth/config/",
}: {
  children: React.ReactNode;
  initialConfig: AuthConfig;
  authConfigUrl?: string;
}) {
  const [config, setConfig] = React.useState<AuthConfig | null>(initialConfig);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const refresh = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const next = await getAuthConfigClient(authConfigUrl);
      setConfig(next);
    } catch (e) {
      setError(e instanceof Error ? e.message : "config_fetch_failed");
    } finally {
      setLoading(false);
    }
  }, [authConfigUrl]);

  const value = React.useMemo(
    () => ({ config, loading, error, refresh }),
    [config, loading, error, refresh]
  );

  return <AuthConfigContext.Provider value={value}>{children}</AuthConfigContext.Provider>;
}

export function useAuthConfig() {
  const ctx = React.useContext(AuthConfigContext);
  if (!ctx) throw new Error("useAuthConfig must be used within <AuthConfigProvider />");
  return ctx;
}
