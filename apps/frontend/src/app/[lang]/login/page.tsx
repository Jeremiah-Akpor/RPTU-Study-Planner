import { Metadata } from "next";
import Link from "next/link";
import HomeClient from "@/components/pages/homepage";
import { getAuthConfigServer } from "@/lib/api/server/auth.server";
import { getDictionary } from "@/app/i18n/utils";

export const metadata: Metadata = {
  title: "RPTU Study Planner",
  description:
    "Plan your studies, track your progress, and receive rule-based feedback — powered by the official examination regulations.",
};

export default async function LoginPage({
  params,
}: {
  params: { lang: "de" | "en" };
}) {
  try {
    const { lang } = await params;
    const dict = await getDictionary(lang);
    const config = await getAuthConfigServer();


    return (
      <HomeClient
        lang={lang}
        dict={dict}
        initialConfig={config}
        showLoginOnly={true}
        useCustomPath={true}
        customPath="login"
      />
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
          {/* top badge */}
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
                background: "#f59e0b", // amber dot
                display: "inline-block",
              }}
            />
            Service status: temporarily unavailable
          </div>

          <h1 style={{ marginTop: 14, marginBottom: 8, fontSize: 22 }}>
            We can’t reach the login service
          </h1>

          <p
            style={{
              margin: 0,
              lineHeight: 1.55,
              color: "rgba(229,231,235,0.85)",
            }}
          >
            If the problem continues, please contact the administrator.
          </p>

          {/* actions */}
          <div
            style={{
              display: "flex",
              gap: 12,
              marginTop: 18,
              flexWrap: "wrap",
            }}
          >
            {/* Retry: simplest pro version is just reload */}
            <Link
              href="/"
              style={{
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                padding: "10px 14px",
                borderRadius: 12,
                background: "rgba(255,255,255,0.12)",
                border: "1px solid rgba(255,255,255,0.18)",
                color: "rgba(255,255,255,0.92)",
                textDecoration: "none",
                fontWeight: 600,
              }}
            >
              Retry
            </Link>
          </div>

          {/* subtle hint */}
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
