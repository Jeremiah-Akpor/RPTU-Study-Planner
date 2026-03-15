"use client";
import * as React from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { Button } from "@/components/ui/button/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import Image from "next/image";
import { apiFetch } from "@/lib/api/apiFetcher";
import { LoginResponseSchema } from "@/lib/api/schemas/auth";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";

//  Cached global auth config
import { useAuthConfig } from "@/components/auth/auth-config";

type LoginFormProps = {
  title?: string;
  subtitle?: string;

  // UI toggles
  showForgotPassword?: boolean;
  showSignupLink?: boolean;
  showSocialButtons?: boolean;
  showRightPanel?: boolean;
  footerNote?: string;
  wrapperClassName?: string;


  rightPanelImage?: string;

  // Routing
  redirectTo?: string;

  // Styling
  variant?: "solid" | "glass";

  // OIDC button label (URL comes from config)
  oidcButtonLabel?: string;
  useAuthConfig?: boolean;
  authConfigUrl?: string;
  oidcStartUrl?: string;
};

export async function ensureCsrfCookie(): Promise<void> {
  await apiFetch("/auth/csrf/", {
    method: "GET",
    cache: "no-store",
    redirectOnAuthError: false,
  });
}

export async function sessionLogin(email: string, password: string): Promise<void> {
  const raw = await apiFetch<unknown>("/auth/session/login/", {
    method: "POST",
    cache: "no-store",
    redirectOnAuthError: false,
    body: JSON.stringify({ email, password }),
  });

  const data = LoginResponseSchema.parse(raw);

  if (!data.ok) {
    throw new Error(data.error || "login_failed");
  }
}


function humanizeError(code: string) {
  switch (code) {
    case "invalid_credentials":
      return "Invalid email or password.";
    case "password_login_disabled":
      return "Password login is disabled. Please use the University sign-in.";
    case "csrf_failed":
    case "csrf_missing":
      return "Security token error. Please refresh and try again.";
    case "login_failed":
      return "Login failed. Please try again.";
    default:
      return code;
  }
}

function withNextParam(baseUrl: string, next: string) {
  if (!next) return baseUrl;
  if (baseUrl.includes("next=")) return baseUrl;
  const sep = baseUrl.includes("?") ? "&" : "?";
  return `${baseUrl}${sep}next=${encodeURIComponent(next)}`;
}

export default function LoginForm({
  title = "Welcome back",
  subtitle = "Sign in to your RPTU Bachelor Informatik Career Planner",

  showForgotPassword = false,
  showSignupLink = false,
  showSocialButtons = false,
  showRightPanel = true,
  footerNote = "You will be redirected to the University identity provider to sign in.",
  wrapperClassName,


  rightPanelImage = "/suit.webp",

  redirectTo = "/en/planner",
  variant = "glass",

  oidcButtonLabel = "Sign in with University",
}: LoginFormProps) {
  const router = useRouter();
  const searchParams = useSearchParams();

  //  global cached auth config
  const { config, loading: configLoading } = useAuthConfig();

  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");

  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  // allow /login?next=/student/dashboard
  const next = searchParams.get("next") || redirectTo;

  // resolved mode + oidc url
  const resolvedMode = config?.auth_mode ?? "local";
  const resolvedOidcStartUrl =
    config?.student_oidc_start_url ?? "/auth/start/student/";
  const oidcHref = withNextParam(resolvedOidcStartUrl, next);

  const cardBackground =
    variant === "glass" ? "bg-white/5 backdrop-blur-xl" : "bg-card";
  const cardShadow =
    variant === "glass" ? "shadow-2xl shadow-black/50" : "shadow-2xl shadow-black/40";

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (isSubmitting) return;

    setError(null);
    setIsSubmitting(true);

    try {
      await ensureCsrfCookie();
      await sessionLogin(email.trim().toLowerCase(), password);

      router.push(next);
      router.refresh();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "login_failed";
      setError(humanizeError(msg));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    // IMPORTANT: no min-h-screen or bg-background here (PlasmaBackground owns that)
    <div className={["dark bg-transparent", wrapperClassName ?? "w-full"].filter(Boolean).join(" ")}>
      <GlowCard
        maxWidth="4xl"
        cardBgClassName={cardBackground}
        className={cardShadow}
      >
        <GlowCardContent className="p-0">
          <div
            className={[
              "w-full min-h-[520px] md:min-h-[560px]",
              "overflow-hidden rounded-2xl",
              "text-card-foreground",
              "grid",
              showRightPanel ? "md:grid-cols-2" : "grid-cols-1",
            ].join(" ")}
          >
            {/* Left panel */}
            <div className="p-8 md:p-10 flex flex-col justify-center">
          <div className="mb-8">
            <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
            <p className="text-sm text-muted-foreground mt-2">{subtitle}</p>
          </div>

          {/* Prevent "flash" of local fields before config arrives */}
          {configLoading ? (
            <div className="space-y-4">
              <div className="h-10 rounded-md bg-white/10" />
              <div className="h-10 rounded-md bg-white/10" />
              <div className="h-10 rounded-md bg-white/10" />
              <p className="text-xs text-muted-foreground">
                Loading sign-in options…
              </p>
            </div>
          ) : resolvedMode === "oidc" ? (
            <div className="space-y-4">
              <Button asChild className="w-full">
                <a href={oidcHref}>{oidcButtonLabel}</a>
              </Button>

              <p className="text-xs text-muted-foreground">
                {footerNote}
              </p>
            </div>
          ) : (
            <form onSubmit={onSubmit} className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="email">University Email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="me@rptu.de"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  disabled={isSubmitting}
                />
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between gap-3">
                  <Label htmlFor="password">Password</Label>

                  {showForgotPassword && (
                    <link
                      className="text-xs text-muted-foreground hover:text-foreground underline underline-offset-4"
                      href="/forgot-password"
                    >
                      Forgot your password?
                    </link>
                  )}
                </div>

                <Input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  disabled={isSubmitting}
                />
              </div>

              {error && (
                <div className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm">
                  {error}
                </div>
              )}

              <Button type="submit" className="w-full" disabled={isSubmitting}>
                {isSubmitting ? "Signing in..." : "Login"}
              </Button>

              {showSocialButtons && (
                <div className="text-sm text-muted-foreground">
                  Social login will be added via OIDC (University IDP).
                </div>
              )}

              {showSignupLink && (
                <p className="text-center text-sm text-muted-foreground">
                  Don&apos;t have an account?{" "}
                  <link
                    className="underline underline-offset-4 hover:text-foreground"
                    href="/signup"
                  >
                    Sign up
                  </link>
                </p>
              )}
            </form>
          )}
        </div>

            {/* Right panel (image) */}
            {showRightPanel && (
              <div className="hidden md:block relative">
                <div className="absolute inset-0">
                  <Image
                    src={rightPanelImage}
                    alt=""
                    fill
                    priority
                    sizes="100vw"
                    className="object-cover"
                  />
                </div>
                <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/40 to-black/80" />
                <div className="relative z-10 h-full flex items-end p-6">
                  <div className="space-y-2">
                    <p className="text-sm uppercase tracking-wider text-white/70">
                      RPTU Study Planner
                    </p>
                    <h2 className="text-2xl font-semibold text-white">
                      Plan smarter, stress less.
                    </h2>
                  </div>
                </div>
              </div>
            )}
          </div>
        </GlowCardContent>
      </GlowCard>
    </div>
  );
}
