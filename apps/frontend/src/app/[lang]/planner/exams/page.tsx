import { Metadata } from "next";
import { redirect } from "next/navigation";
import type { Lang } from "@/app/i18n/types";
import { getDictionary } from "@/app/i18n/utils";
import {
  getStudentMeServer,
  isOnboardingDone,
} from "@/lib/api/server/server-data";
import { PlannerShell } from "@/components/planner/PlannerShell";
import { PlannerExamsClient } from "@/app/[lang]/planner/exams/PlannerExamsClient";

export const metadata: Metadata = {
  title: "RPTU Study Planner - Exams",
  description:
    "Plan your studies, track your progress, and receive rule-based feedback — powered by the official examination regulations.",
};

export default async function PlannerExamsPage({
  params,
}: {
  params: { lang: Lang };
}) {
  const { lang } = await params;
  const dict = await getDictionary(lang);
  const me = await getStudentMeServer({
    lang,
    nextPath: `/${lang}/planner/exams`,
  });

  if (!me || !isOnboardingDone(me.profile.onboarding_progress)) {
    redirect(`/${lang}/planner`);
  }

  return (
    <PlannerShell dict={dict} lang={lang} usePlasma={false}>
      <PlannerExamsClient dict={dict} lang={lang} initialMe={me} />
    </PlannerShell>
  );
}
