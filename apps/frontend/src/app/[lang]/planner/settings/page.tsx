import { Metadata } from "next";
import { redirect } from "next/navigation";
import type { Lang } from "@/app/i18n/types";
import { getDictionary } from "@/app/i18n/utils";
import {
  getStudentMeServer,
  isOnboardingDone,
} from "@/lib/api/server/server-data";
import { PlannerShell } from "@/components/planner/PlannerShell";
import { Badge } from "@/components/ui/badge";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { SettingsLanguageBlock } from "@/app/[lang]/planner/settings/SettingsLanguageBlock";

export const metadata: Metadata = {
  title: "RPTU Study Planner - Settings",
  description:
    "Plan your studies, track your progress, and receive rule-based feedback — powered by the official examination regulations.",
};

export default async function PlannerSettingsPage({
  params,
}: {
  params: { lang: Lang };
}) {
  const { lang } = await params;
  const dict = await getDictionary(lang);
  const me = await getStudentMeServer({
    lang,
    nextPath: `/${lang}/planner/settings`,
  });

  if (!me || !isOnboardingDone(me.profile.onboarding_progress)) {
    redirect(`/${lang}/planner`);
  }

  return (
    <PlannerShell dict={dict} lang={lang} usePlasma={false}>
      <div className="space-y-8">
        <GlowCard maxWidth="7xl">
          <GlowCardContent className="p-6 md:p-10 space-y-6">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
              <div className="space-y-2">
                <p className="text-xs uppercase tracking-[0.32em] text-teal-200/70">
                  {dict.planner.sidebar.items.settings}
                </p>
                <h1 className="text-2xl md:text-3xl font-semibold text-white/90">
                  {dict.planner.sidebar.items.settings}
                </h1>
                <p className="text-sm text-white/60 max-w-2xl">
                  {dict.planner.sidebar.descriptions.settings}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Badge className="bg-white/10 text-white/80 border border-white/15">
                  {me.profile.program_code || "Program"}
                </Badge>
                <Badge className="bg-white/10 text-white/80 border border-white/15">
                  {me.profile.po_code || "PO"}
                </Badge>
                {me.profile.specialization_code ? (
                  <Badge className="bg-teal-400/20 text-teal-100 border border-teal-300/40">
                    {me.profile.specialization_code}
                  </Badge>
                ) : null}
              </div>
            </div>
          </GlowCardContent>
        </GlowCard>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {/* <div className="rounded-2xl border border-white/10 bg-[#050b18] p-5 md:p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white/90">
                Planner behavior
              </h2>
              <Badge className="bg-white/10 text-white/70 border border-white/15 text-[11px] uppercase tracking-[0.2em]">
                Beta
              </Badge>
            </div>
            <p className="mt-2 text-sm text-white/60">
              Control how semesters are balanced, what gets pinned, and when the
              plan regenerates.
            </p>
            <div className="mt-4 space-y-3 text-sm text-white/80">
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Auto-balance on profile changes</span>
                <span className="text-xs text-teal-200">On</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Respect admin semester hints</span>
                <span className="text-xs text-teal-200">High</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Move electives later when crowded</span>
                <span className="text-xs text-white/60">Recommended</span>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-white/10 bg-[#050b18] p-5 md:p-6">
            <h2 className="text-base font-semibold text-white/90">
              Notifications
            </h2>
            <p className="mt-2 text-sm text-white/60">
              Decide what updates you want to receive from the planner.
            </p>
            <div className="mt-4 space-y-3 text-sm text-white/80">
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Plan validation alerts</span>
                <span className="text-xs text-teal-200">Enabled</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Replacement rule updates</span>
                <span className="text-xs text-white/60">Muted</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Exam attempt reminders</span>
                <span className="text-xs text-white/60">Monthly</span>
              </div>
            </div>
          </div> */}

          <SettingsLanguageBlock dict={dict} lang={lang} />
        {/* </div>

        <div className="grid grid-cols-1 gap-4"> */}
          <div className="rounded-2xl border border-white/10 bg-[#050b18] p-5 md:p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white/90">
                Integrations
              </h2>
              <Badge className="bg-white/10 text-white/70 border border-white/15 text-[11px] uppercase tracking-[0.2em]">
                Coming soon
              </Badge>
            </div>
            <p className="mt-2 text-sm text-white/60">
              Connect external systems to streamline planning.
            </p>
            <div className="mt-4 space-y-3 text-sm text-white/80">
              {/* <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Calendar sync</span>
                <span className="text-xs text-white/60">Waiting list</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Grade import</span>
                <span className="text-xs text-white/60">Planned</span>
              </div> */}
              <div className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-3 py-2">
                <span>Adviser approvals</span>
                <span className="text-xs text-white/60">In review</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </PlannerShell>
  );
}
