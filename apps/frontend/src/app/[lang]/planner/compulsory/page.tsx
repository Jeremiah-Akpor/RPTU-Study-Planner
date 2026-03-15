import { Metadata } from "next";
import { redirect } from "next/navigation";
import type { Lang } from "@/app/i18n/types";
import { getDictionary } from "@/app/i18n/utils";
import {
  getStudentMeServer,
  isOnboardingDone,
} from "@/lib/api/server/server-data";
import { PlannerShell } from "@/components/planner/PlannerShell";
import { PlannerCompulsoryClient } from "@/app/[lang]/planner/compulsory/PlannerCompulsoryClient";

export const metadata: Metadata = {
  title: "RPTU Study Planner - Compulsory",
  description:
    "Plan your studies, track your progress, and receive rule-based feedback — powered by the official examination regulations.",
};

export default async function PlannerCompulsoryPage({
  params,
}: {
  params: { lang: Lang };
}) {
  const { lang } = await params;
  const dict = await getDictionary(lang);
  const me = await getStudentMeServer({
    lang,
    nextPath: `/${lang}/planner/compulsory`,
  });

  if (!me || !isOnboardingDone(me.profile.onboarding_progress)) {
    redirect(`/${lang}/planner`);
  }

  return (
    <PlannerShell dict={dict} lang={lang} usePlasma={false}>
      <PlannerCompulsoryClient dict={dict} lang={lang} initialMe={me} />
    </PlannerShell>
  );
}
