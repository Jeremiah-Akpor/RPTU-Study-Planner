"use client";

import * as React from "react";
import { useStudentMe } from "@/lib/queries/student/profile";
import { Button } from "@/components/ui/button/button";
import { Separator } from "@/components/ui/separator";
import { PlasmaBackground } from "@/components/backgrounds/PlasmaBackground";
import { useRouter } from "next/navigation";

import { TermsStep } from "./steps/TermsStep";
import { ProgramStep } from "./steps/ProgramStep";
import { SpecializationStep } from "./steps/SpecializationStep";
import { SpecModulesStep } from "./steps/SpecModulesStep";
import { SupplementaryStep } from "./steps/SupplementaryStep";

import type { Dict, Lang } from "@/app/i18n/types";
import { languages } from "@/app/i18n/types";
import { LangSwitcher } from "@/components/ui/language-switcher/langSwitcher";

import { LoadingCard } from "@/components/ui/cards/loading";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { WizardShell } from "./WizardShell";

function StepRouter({
  progress,
  dict,
  lang,
}: {
  progress: string;
  dict: Dict;
  lang: Lang;
  useCustomPath?: boolean;
  customPath?: string;
}) {
  switch (progress) {
    case "accept_terms":
    case "ACCEPT_TERMS":
      return <TermsStep lang={lang} dict={dict} />;

    case "choosing_program":
    case "CHOOSING_PROGRAM":
      return <ProgramStep dict={dict} lang={lang} />;

    case "choosing_specialization":
    case "CHOOSING_SPECIALIZATION":
      return <SpecializationStep dict={dict} lang={lang} />;

    case "choosing_specialization_modules":
    case "CHOOSING_SPECIALIZATION_MODULES":
      return <SpecModulesStep dict={dict} lang={lang} />;

    case "choosing_supplementary_modules":
    case "CHOOSING_SUPPLEMENTARY_MODULES":
      return <SupplementaryStep dict={dict} lang={lang} />;

    case "done":
    case "DONE":
      return (
        <LoadingCard
          loadingText={dict.planner.onboarding.loadingTitle}
          contentHeight="20vh"
        />
      );

    default:
      return (
        <LoadingCard
          loadingText={dict.planner.onboarding.loadingTitle}
          contentHeight="20vh"
        />
      );
  }
}

export type WizardProps = {
  lang: Lang;
  dict: Dict;
  useCustomPath?: boolean;
  customPath?: string;
};

export function Wizard({ lang, dict, useCustomPath, customPath }: WizardProps) {
  const router = useRouter();
  const { data, isLoading, error, refetch } = useStudentMe();
  const progressRaw = data?.profile?.onboarding_progress ?? null;
  const progress = progressRaw ?? "loading";

  React.useEffect(() => {
    if (!progressRaw) return;
    if (progressRaw.toLowerCase() === "done") {
      router.replace(`/${lang}/planner/dashboard`);
    }
  }, [lang, progressRaw, router]);

  if (isLoading) {
    return (
      <PlasmaBackground  disableOnMobile>
        <div className="w-full px-4 py-10">
          <div className="mx-auto w-full max-w-4xl flex items-center justify-center">
            <LoadingCard
              loadingText={dict.planner.onboarding.loadingTitle}
              contentHeight="20vh"
            />
          </div>
        </div>
      </PlasmaBackground>
    );
  }

  if (error || !data) {
    return (
      <PlasmaBackground disableOnMobile>
        <div className="min-h-[60vh] flex items-center justify-center">
          <GlowCard>
            <GlowCardContent className="py-6 space-y-4">
              <div className="text-2xl md:text-3xl font-semibold tracking-tight text-white/90">
                {dict.planner.onboarding.loadingError}
              </div>
              <Separator className="my-4" />
              <div className="text-sm opacity-80 text-white/90">
                {(error as Error)?.message ?? "Unknown error"}
              </div>
              <Button
                variant="link"
                onClick={() => refetch()}
                className="bg-white/10 hover:bg-white/15 text-teal-50"
              >
                {dict.planner.onboarding.retry}
              </Button>
            </GlowCardContent>
          </GlowCard>
        </div>
      </PlasmaBackground>
    );
  }

  return (
    <PlasmaBackground disableOnMobile disablePlasma>
      <div >
        <div className="fixed top-4 right-5 z-50">
          <LangSwitcher
            lang={lang}
            languages={languages}
            useCustomPath={useCustomPath}
            customPath={customPath}
          />
        </div>

        <WizardShell stepKey={progress} dict={dict} showStepDots>
          <StepRouter progress={progress} dict={dict} lang={lang} />
        </WizardShell>
      </div>
    </PlasmaBackground>
  );
}
