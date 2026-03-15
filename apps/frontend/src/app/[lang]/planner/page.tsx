import { Metadata } from "next";
import { redirect } from "next/navigation";
import { getDictionary } from "@/app/i18n/utils";
import type { Lang } from "@/app/i18n/types";
import { Wizard } from "./onboarding/Wizard";
import { getStudentMeServer, isOnboardingDone } from "../../../lib/api/server/server-data";

export const metadata: Metadata = {
  title: "RPTU Study Planner",
  description:
    "Plan your studies, track your progress, and receive rule-based feedback — powered by the official examination regulations.",
};

export default async function PlannerPage({
  params,
}: {
  params: { lang: Lang };
}) {
  const { lang } = await params;
  const dict = await getDictionary(lang);
  const me = await getStudentMeServer({
    lang,
    nextPath: `/${lang}/planner`,
  });

  if (me && isOnboardingDone(me.profile.onboarding_progress)) {
    redirect(`/${lang}/planner/dashboard`);
  }

  return (
    <Wizard
      lang={lang}
      dict={dict}
      useCustomPath={true}
      customPath={`/planner`}
    />
  );
}
