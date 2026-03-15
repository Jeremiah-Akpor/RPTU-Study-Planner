import { Metadata } from "next";
import { redirect } from "next/navigation";
import type { Lang } from "@/app/i18n/types";
import { getDictionary } from "@/app/i18n/utils";
import {
  getStudentMeServer,
  isOnboardingDone,
} from "@/lib/api/server/server-data";
import { PlannerShell } from "@/components/planner/PlannerShell";
import { PlannerProfileClient } from "@/app/[lang]/planner/profile/PlannerProfileClient";
import { getAuthConfigServer } from "@/lib/api/server/auth.server";

export const metadata: Metadata = {
  title: "RPTU Study Planner - Profile",
  description:
    "Plan your studies, track your progress, and receive rule-based feedback — powered by the official examination regulations.",
};

export default async function PlannerProfilePage({
  params,
}: {
  params: { lang: Lang };
}) {
  const { lang } = await params;
  const dict = await getDictionary(lang);
  const me = await getStudentMeServer({
    lang,
    nextPath: `/${lang}/planner/profile`,
  });
  const authConfig = await getAuthConfigServer();

  if (!me || !isOnboardingDone(me.profile.onboarding_progress)) {
    redirect(`/${lang}/planner`);
  }

  return (
    <PlannerShell dict={dict} lang={lang} usePlasma={false}>
      <PlannerProfileClient
        dict={dict}
        lang={lang}
        initialMe={me}
        authMode={authConfig.auth_mode}
      />
    </PlannerShell>
  );
}
