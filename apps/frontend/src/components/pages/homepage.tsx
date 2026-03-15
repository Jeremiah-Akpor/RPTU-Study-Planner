"use client";

import * as React from "react";
import {PlasmaBackground} from "@/components/backgrounds/PlasmaBackground";
import TextTypeAnimated from "@/components/text_animation/TextTypeAnimated";
import LoginForm from "@/components/login/login-form";
import { AuthConfigProvider } from "@/components/auth/auth-config";
import type { AuthConfig } from "@/lib/api/schemas/auth";

import type { Dict, Lang } from "@/app/i18n/types";
import { languages } from "@/app/i18n/types";
import LangSwitcher from "../ui/language-switcher/langSwitcher";
import { HoverBorderGradient } from "../ui/hover-border-gradient";

type HomeClientProps = {
  initialConfig: AuthConfig;
  lang: Lang;
  dict: Dict;
  showLoginOnly?: boolean;
  useCustomPath?: boolean;
  customPath?: string;
};

export default function HomeClient({
  initialConfig,
  lang,
  dict,
  showLoginOnly = false,
  useCustomPath = false,
  customPath,
}: HomeClientProps) {


  const [showLogin, setShowLogin] = React.useState(showLoginOnly);
  const loginRef = React.useRef<HTMLElement | null>(null);

  function handleGetStarted() {
    if (showLoginOnly) return;

    setShowLogin(true);
    requestAnimationFrame(() => {
      loginRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    });
  }

  return (
    <AuthConfigProvider initialConfig={initialConfig}>
      <div className="fixed top-4 right-5 z-50">
        <LangSwitcher
          lang={lang}
          languages={languages}
          useCustomPath={useCustomPath}
          customPath={customPath}
        />
      </div>

      <PlasmaBackground disableOnMobile>
        <div className="min-h-screen snap-y snap-mandatory overflow-y-auto">
          {/* HERO */}
          {!showLoginOnly && (
            <main className="min-h-screen snap-start flex items-center justify-center px-6">
              <div className="text-center max-w-2xl">
                <p className="mb-3 text-sm uppercase tracking-widest text-slate-400">
                  {dict.hero.title}
                </p>

                <h1 className="text-4xl md:text-5xl font-semibold tracking-tight text-white">
                  RPTU{" "}
                  <TextTypeAnimated
                    text="Study Planner"
                    className="inline-block text-teal-300"
                  />
                </h1>

                <p className="mt-6 text-base md:text-lg text-slate-200">
                  {dict.hero.subtitle}
                </p>

                <div className="mt-10 flex justify-center">
                  <HoverBorderGradient
                    containerClassName="rounded-full"
                    as="button"
                    onClick={handleGetStarted}
                    className="flex items-center gap-2 rounded-full bg-teal-500/20 backdrop-blur border border-white/10 text-teal-50 px-5 py-2.5 hover:bg-white/10 transition"
                  >
                    {dict.hero.cta}
                  </HoverBorderGradient>
                </div>

                <p className="mt-6 text-xs text-slate-400">
                  {dict.hero.footerNote}
                </p>
              </div>
            </main>
          )}

          {/* LOGIN */}
          <section
            ref={loginRef}
            id="login"
            className={[
              "min-h-screen snap-start flex items-center justify-center px-6",
              showLogin || showLoginOnly ? "block" : "hidden",
              !showLoginOnly && "border-t border-white/5",
            ]
              .filter(Boolean)
              .join(" ")}
          >
            <div className="w-full flex justify-center">
              <div className="w-full max-w-4xl">
                <h1 className="animate-fade-up text-2xl md:text-3xl font-semibold tracking-tight text-white/90 justify-center flex mb-6">
                  RPTU{" "}
                  <TextTypeAnimated
                    text=" Study Planner"
                    className="inline-block text-teal-300"
                  />
                </h1>

                <div className="animate-fade-up">
                  <LoginForm
                    useAuthConfig
                    wrapperClassName="px-1 py-1"
                    authConfigUrl="/auth/config/"
                    oidcStartUrl={`/auth/start/student/?next=/THIS_SHOULD_SHOW`}
                    oidcButtonLabel={dict.login.oidcButton}
                    variant="solid"
                    title={dict.login.title}
                    subtitle={dict.login.subtitle}
                    footerNote={dict.login.footerNote}
                    showSocialButtons={false}
                    showSignupLink={false}
                    showForgotPassword={false}
                    showRightPanel={true}
                    rightPanelImage="/suit.webp"
                    redirectTo={`/${lang}/planner`}
                  />
                </div>
              </div>
            </div>
          </section>
        </div>
      </PlasmaBackground>
    </AuthConfigProvider>
  );
}
