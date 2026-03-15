"use client";

import * as React from "react";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { Badge } from "@/components/ui/badge";
import { useStudentMe } from "@/lib/queries/student/profile";
import { summarizePlanItems } from "@/lib/utils/planner";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";
import type { LanguageProps } from "@/app/i18n/types";
import type { StudentMe } from "@/lib/api/schemas/student";

type PlannerProgressClientProps = LanguageProps & {
  initialMe: StudentMe;
};

type ProgressSlice = {
  label: string;
  total: number;
  passed: number;
  color: string;
};

export function PlannerProgressClient({
  dict,
  initialMe,
  lang,
}: PlannerProgressClientProps) {
  const { data } = useStudentMe();
  const me = data ?? initialMe;
  const plan = me?.plan;
  const { creditLabelText } = usePlannerSettings();
  const withCreditLabel = React.useCallback(
    (label: string) => label.replace("CP", creditLabelText),
    [creditLabelText]
  );

  const slices = React.useMemo<ProgressSlice[]>(() => {
    const buckets = plan?.buckets ?? {};
    const summaries = summarizePlanItems(me as StudentMe, lang);

    const byBucket: Record<
      string,
      { total: number; passed: number; label: string }
    > = {};

    for (const item of summaries) {
      if (item.kind !== "catalog") continue;
      const bucketKey = item.bucketKey;
      if (!bucketKey) continue;
      const bucket = buckets[bucketKey];
      const label = bucket?.name_en || bucket?.name_de || bucketKey;

      if (!byBucket[bucketKey]) {
        byBucket[bucketKey] = {
          total: 0,
          passed: 0,
          label,
        };
      }

      const creditPoints = Number(item.creditPoints ?? 0);
      byBucket[bucketKey].total += creditPoints;
      if (item.status === "passed") {
        byBucket[bucketKey].passed += creditPoints;
      }
    }

    const entries = Object.values(byBucket).filter((entry) => entry.total > 0);
    const palette = [
      "from-teal-400/70 via-cyan-300/50 to-emerald-300/60",
      "from-sky-400/70 via-blue-300/50 to-indigo-300/60",
      "from-amber-400/70 via-orange-300/50 to-rose-300/60",
      "from-fuchsia-400/70 via-pink-300/50 to-rose-200/60",
    ];

    return entries
      .sort((a, b) => b.total - a.total)
      .map((entry, idx) => ({
        label: entry.label,
        total: entry.total,
        passed: entry.passed,
        color: palette[idx % palette.length],
      }));
  }, [plan]);

  const overall = React.useMemo(() => {
    const required = me?.profile?.required_total_credit_points ?? null;
    const earned = me?.profile?.earned_credit_points ?? 0;
    const target = required ?? slices.reduce((sum, slice) => sum + slice.total, 0);
    const pct = target > 0 ? Math.round((earned / target) * 100) : 0;
    return { required: target, earned, pct };
  }, [me?.profile?.earned_credit_points, me?.profile?.required_total_credit_points, slices]);

  return (
    <div className="space-y-8">
      <GlowCard maxWidth="7xl">
        <GlowCardContent className="p-6 md:p-10 space-y-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-[0.28em] text-teal-200/70">
                {dict.planner?.progressPage?.eyebrow ?? "Progress overview"}
              </p>
              <h1 className="text-2xl md:text-3xl font-semibold text-white/90">
                {dict.planner?.sidebar?.items?.progress ?? "Progress"}
              </h1>
              <p className="text-sm text-white/60 max-w-2xl">
                {dict.planner?.sidebar?.descriptions?.progress ??
                  "Monitor credit completion and milestones."}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {withCreditLabel(
                    dict.planner?.progressPage?.earnedLabel ?? "Earned CP"
                  )}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {overall.earned}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {withCreditLabel(
                    dict.planner?.progressPage?.requiredLabel ?? "Required CP"
                  )}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {overall.required || "—"}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.progressPage?.completionLabel ??
                    "Completion"}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {overall.pct}%
                </div>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {dict.planner?.progressPage?.tag ?? "Credits snapshot"}
            </Badge>
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {dict.planner?.progressPage?.statusTag ?? "Synced with plan"}
            </Badge>
          </div>

          <div className="rounded-2xl border border-white/10 bg-black/30 p-4 md:p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-white/60">
              <span>{dict.planner?.progressPage?.overallLabel ?? "Overall"}</span>
              <span className="tabular-nums text-white/80">
                {overall.earned} / {overall.required || "—"}{" "}
                {creditLabelText}
              </span>
            </div>
            <div className="mt-2 h-2 rounded-full bg-white/10 overflow-hidden">
              <div
                className="h-2 rounded-full bg-gradient-to-r from-teal-400/70 via-cyan-300/50 to-emerald-300/60"
                style={{ width: `${overall.pct}%` }}
              />
            </div>
          </div>
        </GlowCardContent>
      </GlowCard>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-white/90">
            {dict.planner?.progressPage?.bucketsTitle ?? "Bucket breakdown"}
          </h2>
          <p className="text-sm text-white/50">
            {dict.planner?.progressPage?.bucketsHint ??
              "Progress by curriculum bucket based on planned modules."}
          </p>
        </div>

        {slices.length === 0 ? (
          <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-6 text-sm text-white/60">
            {dict.planner?.progressPage?.empty ??
              "No modules available for progress tracking yet."}
          </div>
        ) : (
          <div className="space-y-4">
            {slices.map((slice) => {
              const pct =
                slice.total > 0
                  ? Math.round((slice.passed / slice.total) * 100)
                  : 0;
              return (
                <div
                  key={slice.label}
                  className="rounded-2xl border border-white/10 bg-white/[0.03] p-4 md:p-5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="text-sm font-semibold text-white/90">
                      {slice.label}
                    </div>
                    <div className="text-xs text-white/60 tabular-nums">
                      {slice.passed} / {slice.total}{" "}
                      {creditLabelText}
                    </div>
                  </div>
                  <div className="mt-3 h-2 rounded-full bg-white/10 overflow-hidden">
                    <div
                      className={`h-2 rounded-full bg-gradient-to-r ${slice.color}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
