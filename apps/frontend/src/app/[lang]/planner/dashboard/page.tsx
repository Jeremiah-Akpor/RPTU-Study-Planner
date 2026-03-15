import { redirect } from "next/navigation";
import type { Lang } from "@/app/i18n/types";
import { getDictionary } from "@/app/i18n/utils";
import {
  getStudentMeServer,
  isOnboardingDone,
} from "@/lib/api/server/server-data";
import { DashboardClient } from "./DashboardClient";

export default async function Page({
  params,
}: {
  params: { lang: Lang };
}) {
  const { lang } = await params;
  const dict = await getDictionary(lang);
  const me = await getStudentMeServer({
    lang,
    nextPath: `/${lang}/planner/dashboard`,
  });

  if (!me || !isOnboardingDone(me.profile.onboarding_progress)) {
    redirect(`/${lang}/planner`);
  }

  return <DashboardClient me={me} dict={dict} lang={lang} />;
}
