"use client";

import * as React from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { EditableModuleItem } from "@/components/planner/EditableModuleItem";
import { useResetPlanToDefault, useStudentMe, useUpdateStudentProfile } from "@/lib/queries/student/profile";
import { summarizePlanItems } from "@/lib/utils/planner";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";

import type { StudentMe } from "@/lib/api/schemas/student";
import type { LanguageProps } from "@/app/i18n/types";

type PlannerPlanClientProps = LanguageProps & {
  initialMe: StudentMe;
};

type PlanEntry = {
  code: string;
  title: string;
  semester: number;
  creditPoints: number;
  offeredIn: string;
  moduleType: string;
  status: string;
  isCustom: boolean;
  attempts?: number;
  maxAttempts?: number | null;
  url?: string | null;
  bucketKey?: string | null;
  bucketType?: string | null;
};

export function PlannerPlanClient({
  dict,
  lang,
  initialMe,
}: PlannerPlanClientProps) {
  const { data } = useStudentMe();
  const me = data ?? initialMe;
  const { creditLabelText } = usePlannerSettings();
  const updateProfileMutation = useUpdateStudentProfile();
  const resetPlanMutation = useResetPlanToDefault();
  const [avgCpInput, setAvgCpInput] = React.useState<string>(() =>
    me?.profile?.avg_cp_per_semester
      ? String(me.profile.avg_cp_per_semester)
      : ""
  );
  const [pendingAvgCp, setPendingAvgCp] = React.useState<number | null>(null);
  const [pendingTarget, setPendingTarget] = React.useState<number | null>(null);

  const avgCpPerSemester = me?.profile?.avg_cp_per_semester ?? null;

  React.useEffect(() => {
    if (avgCpPerSemester === null) {
      setAvgCpInput("");
      return;
    }
    setAvgCpInput(String(avgCpPerSemester));
  }, [avgCpPerSemester]);
  const targetSemesters = me?.profile?.target_semesters ?? 6;
  const withCreditLabel = React.useCallback(
    (label: string) => label.replace("CP", creditLabelText),
    [creditLabelText]
  );

  const summaries = React.useMemo(
    () => summarizePlanItems(me as StudentMe, lang),
    [me, lang]
  );
  const selectedCatalogCodes = React.useMemo(() => {
    const items = me?.plan?.items ?? [];
    const seen = new Set<string>();
    for (const item of items) {
      if (item.ref.kind === "catalog") {
        seen.add(item.ref.code);
      }
    }
    return Array.from(seen);
  }, [me?.plan?.items]);
  const selectedCustomCodes = React.useMemo(() => {
    const items = me?.plan?.items ?? [];
    const seen = new Set<string>();
    for (const item of items) {
      if (item.ref.kind === "custom") {
        seen.add(item.ref.code);
      }
    }
    return Array.from(seen);
  }, [me?.plan?.items]);
  const semesters = React.useMemo(() => {
    const map = new Map<number, { items: PlanEntry[]; total: number }>();
    for (let i = 1; i <= targetSemesters; i += 1) {
      map.set(i, { items: [], total: 0 });
    }

    for (const item of summaries) {
      const semester = item.semester ?? 1;
      const bucket = map.get(semester) ?? { items: [], total: 0 };
      const entry: PlanEntry = {
        code: item.code,
        title: item.title,
        semester,
        creditPoints: Number(item.creditPoints ?? 0),
        offeredIn: item.offeredIn ?? "WS/SS",
        moduleType: item.moduleType ?? "",
        status: item.status ?? "planned",
        isCustom: item.kind === "custom",
        attempts: item.attempts ?? undefined,
        maxAttempts: item.maxAttempts ?? null,
        url: item.url ?? null,
        bucketKey: item.bucketKey ?? null,
        bucketType: item.bucketType ?? null,
      };
      bucket.items.push(entry);
      bucket.total += entry.creditPoints;
      map.set(semester, bucket);
    }

    for (const bucket of map.values()) {
      bucket.items.sort((a, b) =>
        a.title.localeCompare(b.title, undefined, { sensitivity: "base" })
      );
    }

    return Array.from(map.entries())
      .map(([semester, bucket]) => ({
        semester,
        items: bucket.items,
        total: bucket.total,
      }))
      .sort((a, b) => a.semester - b.semester);
  }, [summaries, targetSemesters]);

  const totals = React.useMemo(() => {
    return semesters.reduce(
      (acc, semester) => {
        acc.total += semester.total;
        return acc;
      },
      { total: 0 }
    );
  }, [semesters]);

  const onRegenerate = async (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = avgCpInput.trim();
    const avgCp: number | null =
      trimmed.length === 0 ? null : Number.parseInt(trimmed, 10);
    if (trimmed.length > 0 && (typeof avgCp !== "number" || !Number.isFinite(avgCp) || avgCp <= 0)) {
      return;
    }
    if (avgCp && totals.total > 0) {
      const impliedTarget = Math.max(1, Math.ceil(totals.total / avgCp));
      setPendingAvgCp(avgCp);
      setPendingTarget(impliedTarget);
      return;
    }
    await updateProfileMutation.mutateAsync({
      avg_cp_per_semester: avgCp,
      regenerate_plan: true,
    });
  };

  const handleAutoBalance = async () => {
    setAvgCpInput("");
    await updateProfileMutation.mutateAsync({
      avg_cp_per_semester: null,
      regenerate_plan: true,
    });
  };

  const onConfirmRegenerate = async () => {
    if (!pendingAvgCp || !pendingTarget) return;
    await updateProfileMutation.mutateAsync({
      avg_cp_per_semester: pendingAvgCp,
      target_semesters: pendingTarget,
      regenerate_plan: true,
    });
    setPendingAvgCp(null);
    setPendingTarget(null);
  };

  const onCancelRegenerate = () => {
    setPendingAvgCp(null);
    setPendingTarget(null);
  };

  return (
    <div className="space-y-8 ">
      <GlowCard maxWidth="7xl">
        <GlowCardContent className="p-6 md:p-10 space-y-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-[0.28em] text-teal-200/70">
                {dict.planner?.plan?.eyebrow ?? "Semester blueprint"}
              </p>
              <h1 className="text-2xl md:text-3xl font-semibold text-white/90">
                {dict.planner?.plan?.title ?? "Your semester plan"}
              </h1>
              <p className="text-sm text-white/60 max-w-2xl">
                {dict.planner?.plan?.subtitle ??
                  "Review the automatically generated plan and tune your load per semester."}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {withCreditLabel(
                    dict.planner?.plan?.totalLabel ?? "Total CP"
                  )}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {totals.total}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.plan?.targetLabel ?? "Target semesters"}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {targetSemesters}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.plan?.currentLabel ?? "Current semester"}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {me?.profile?.current_semester ?? 1}
                </div>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-white/10 bg-black/30 p-5 md:p-6">
            <form
              onSubmit={onRegenerate}
              className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between"
            >
              <div className="space-y-2">
                <div className="text-sm font-semibold text-white/90">
                  {dict.planner?.plan?.avgCpLabel ??
                    withCreditLabel("Average CP per semester")}
                </div>
                <p className="text-xs text-white/50 max-w-md">
                  {dict.planner?.plan?.avgCpHint ??
                    "Leave blank to auto-balance across your target semesters."}
                </p>
                <Input
                  type="number"
                  min={1}
                  value={avgCpInput}
                  onChange={(event) => setAvgCpInput(event.target.value)}
                  placeholder="30"
                  className="bg-white/5 border-white/10 text-white md:w-[220px]"
                />
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={handleAutoBalance}
                  disabled={updateProfileMutation.isPending}
                  className="w-full text-slate-200/80 hover:text-white sm:w-auto"
                >
                  {dict.planner?.plan?.avgCpAuto ?? "Auto balance"}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => resetPlanMutation.mutate()}
                  disabled={resetPlanMutation.isPending}
                  className="w-full text-slate-200/80 hover:text-white sm:w-auto"
                >
                  {dict.planner?.plan?.resetDefault ?? "Reset to default"}
                </Button>
                <Button
                  type="submit"
                  disabled={updateProfileMutation.isPending}
                  className="w-full bg-teal-400/20 text-teal-100 border border-teal-300/40 hover:bg-teal-400/30 sm:w-auto"
                >
                  {updateProfileMutation.isPending
                    ? dict.planner?.saving ?? "Saving…"
                    : dict.planner?.plan?.avgCpSave ?? "Regenerate plan"}
                </Button>
              </div>
            </form>
          </div>
          {pendingAvgCp && pendingTarget ? (
            <GlowCard maxWidth="7xl" >
              <GlowCardContent className="p-5 md:p-6 space-y-3">
                <div className="text-sm font-semibold text-white/90">
                  {dict.planner?.plan?.avgCpNoticeTitle ??
                    withCreditLabel("Average CP impact")}
                </div>
                <p className="text-sm text-white/60">
                  {dict.planner?.plan?.avgCpNotice ??
                    withCreditLabel(
                      "Based on the average CP you entered, your target semesters will be updated."
                    )}
                </p>
                <div className="text-sm text-white/80">
                  {dict.planner?.plan?.avgCpNoticeDetail ??
                    "New target semesters"}:{" "}
                  <span className="font-semibold text-white">
                    {pendingTarget}
                  </span>
                </div>
                <div className="flex gap-2 justify-end">
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={onCancelRegenerate}
                    className="text-slate-200/80 hover:text-white"
                  >
                    {dict.planner?.plan?.avgCpCancel ?? "Cancel"}
                  </Button>
                  <Button
                    type="button"
                    onClick={onConfirmRegenerate}
                    disabled={updateProfileMutation.isPending}
                    className="bg-teal-400/20 text-teal-100 border border-teal-300/40 hover:bg-teal-400/30"
                  >
                    {updateProfileMutation.isPending
                      ? dict.planner?.saving ?? "Saving…"
                      : dict.planner?.plan?.avgCpConfirm ?? "Apply & regenerate"}
                  </Button>
                </div>
              </GlowCardContent>
            </GlowCard>
          ) : null}
        </GlowCardContent>
      </GlowCard>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {semesters.map((semester) => (
          <div
            key={`semester-${semester.semester}`}
            className="rounded-2xl border border-white/10 bg-[#040915] p-5 md:p-6 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)]"
          >
            <div className="flex items-center justify-between mb-4">
              <div>
                <p className="text-xs uppercase tracking-[0.28em] text-white/40">
                  {dict.planner?.plan?.semesterLabel ?? "Semester"}{" "}
                  {semester.semester}
                </p>
                <h2 className="text-lg font-semibold text-white/90">
                  {dict.planner?.plan?.semesterTitle ??
                    "Planned modules"}
                </h2>
              </div>
              <div className="rounded-lg border border-white/10 bg-white/[0.05] px-3 py-2">
                <p className="text-xs text-white/50">
                  {withCreditLabel(
                    dict.planner?.plan?.semesterTotal ?? "Semester CP"
                  )}
                </p>
                <p className="text-base font-semibold text-white/90 tabular-nums">
                  {semester.total}
                </p>
              </div>
            </div>

            {semester.items.length === 0 ? (
              <div className="text-sm text-white/40">
                {dict.planner?.plan?.emptySemester ??
                  "No modules assigned yet."}
              </div>
            ) : (
              <div className="space-y-3">
                {semester.items.map((entry) => (
                  <EditableModuleItem
                    key={`${semester.semester}-${entry.code}`}
                    item={{
                      title: entry.title,
                      code: entry.code,
                      semester: entry.semester,
                      creditPoints: entry.creditPoints,
                      status: entry.status as "planned" | "passed" | "failed",
                      planStatus: entry.status as "planned" | "passed" | "failed",
                      offeredIn: entry.offeredIn,
                      moduleType: entry.moduleType,
                      url: entry.url,
                      attempts: entry.attempts,
                      maxAttempts: entry.maxAttempts ?? null,
                      kind: entry.isCustom ? "custom" : "catalog",
                      bucketKey: entry.bucketKey ?? null,
                      bucketType: entry.bucketType ?? null,
                    }}
                    dict={dict}
                    lang={lang}
                    poCode={me?.profile?.po_code ?? null}
                    specializationCode={me?.profile?.specialization_code ?? null}
                    startingSemester={me?.profile?.starting_semester ?? null}
                    targetSemesters={me?.profile?.target_semesters ?? null}
                    buckets={me?.plan?.buckets ?? {}}
                    selectedCatalogCodes={selectedCatalogCodes}
                    selectedCustomCodes={selectedCustomCodes}
                  />
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
