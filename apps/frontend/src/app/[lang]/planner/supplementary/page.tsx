import { Metadata } from "next";
import { redirect } from "next/navigation";
import type { Lang } from "@/app/i18n/types";
import { getDictionary } from "@/app/i18n/utils";
import {
  getStudentMeServer,
  isOnboardingDone,
} from "@/lib/api/server/server-data";
import { PlannerShell } from "@/components/planner/PlannerShell";
import { PlannerSupplementaryClient } from "@/app/[lang]/planner/supplementary/PlannerSupplementaryClient";

export const metadata: Metadata = {
  title: "RPTU Study Planner - Supplementary",
  description:
    "Plan your studies, track your progress, and receive rule-based feedback — powered by the official examination regulations.",
};

export default async function PlannerSupplementaryPage({
  params,
}: {
  params: { lang: Lang };
}) {
  const { lang } = await params;
  const dict = await getDictionary(lang);
  const me = await getStudentMeServer({
    lang,
    nextPath: `/${lang}/planner/supplementary`,
  });

  if (!me || !isOnboardingDone(me.profile.onboarding_progress)) {
    redirect(`/${lang}/planner`);
  }

  return (
    <PlannerShell dict={dict} lang={lang} usePlasma={false}>
      <PlannerSupplementaryClient dict={dict} lang={lang} initialMe={me} />
    </PlannerShell>
  );
}
