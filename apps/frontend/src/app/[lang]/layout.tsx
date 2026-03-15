import * as React from "react";
import { AuthConfigProvider } from "@/components/auth/auth-config";
import { getAuthConfigServer } from "@/lib/api/server/auth.server";
import type { Dict, Lang } from "../i18n/types";
import { getDictionary } from "@/app/i18n/utils";
import { RetryButton } from "@/components/ui/button/retryButton";

// import { a } from "motion/react-client";

export default async function LangLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ lang: string }>;
}) {
  const param = await params;
  const lang: Lang = (param?.lang as Lang) ?? "de";

  let dict: Dict;
  try {
    dict = await getDictionary(lang);
  } catch {
    dict = await getDictionary("en");
  }

  try {
    const config = await getAuthConfigServer();

    return (
      <AuthConfigProvider initialConfig={config} authConfigUrl="/auth/config/">
        {children}
      </AuthConfigProvider>
    );
  } catch {
    return (
      <main
        style={{
          minHeight: "100vh",
          display: "grid",
          placeItems: "center",
          padding: "24px",
          background: "var(--bg, #0b0f19)",
          color: "var(--text, #e5e7eb)",
        }}
      >
        <div
          style={{
            width: "min(520px, 100%)",
            borderRadius: 16,
            border: "1px solid rgba(255,255,255,0.10)",
            background: "rgba(255,255,255,0.04)",
            boxShadow: "0 20px 60px rgba(0,0,0,0.45)",
            padding: 24,
            backdropFilter: "blur(10px)",
          }}
        >
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 8,
              padding: "6px 10px",
              borderRadius: 999,
              border: "1px solid rgba(255,255,255,0.12)",
              background: "rgba(255,255,255,0.06)",
              fontSize: 12,
              letterSpacing: 0.2,
            }}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: 999,
                background: "#f59e0b",
                display: "inline-block",
              }}
            />
            {dict.errors.backendDownBadge}
          </div>

          <h1 style={{ marginTop: 14, marginBottom: 8, fontSize: 22 }}>
            {dict.errors.backendDownTitle}
          </h1>

          <p
            style={{
              margin: 0,
              lineHeight: 1.55,
              color: "rgba(229,231,235,0.85)",
            }}
          >
            {dict.errors.backendDownDescription}
          </p>

          <div
            style={{
              display: "flex",
              gap: 12,
              marginTop: 18,
              flexWrap: "wrap",
            }}
          >
            <RetryButton label={dict.errors.retry} />
          </div>

          <div
            style={{
              marginTop: 16,
              paddingTop: 14,
              borderTop: "1px solid rgba(255,255,255,0.08)",
              fontSize: 12,
              color: "rgba(229,231,235,0.65)",
            }}
          >
            Error code: AUTH_CONFIG_FETCH_FAILED
          </div>
        </div>
      </main>
    );
  }
}
