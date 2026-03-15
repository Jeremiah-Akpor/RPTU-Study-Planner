"use client";

import * as React from "react";
import { Badge } from "@/components/ui/badge";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { EditableModuleItem } from "@/components/planner/EditableModuleItem";
import { useStudentMe } from "@/lib/queries/student/profile";
import { summarizePlanItems } from "@/lib/utils/planner";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";
import type { LanguageProps } from "@/app/i18n/types";
import type { StudentMe } from "@/lib/api/schemas/student";

type PlannerSupplementaryClientProps = LanguageProps & {
  initialMe: StudentMe;
};

type SupplementaryRow = {
  code: string;
  title: string;
  semester: number;
  creditPoints: number;
  status: "passed" | "failed" | "planned";
  offeredIn?: string | null;
  attempts?: number;
  maxAttempts?: number | null;
  url?: string | null;
  kind: "catalog" | "custom";
  bucketKey?: string | null;
  bucketType?: string | null;
};

export function PlannerSupplementaryClient({
  dict,
  lang,
  initialMe,
}: PlannerSupplementaryClientProps) {
  const { data } = useStudentMe();
  const me = data ?? initialMe;
  const { creditLabelText } = usePlannerSettings();
  const withCreditLabel = React.useCallback(
    (label: string) => label.replace("CP", creditLabelText),
    [creditLabelText]
  );
  const modules = React.useMemo<SupplementaryRow[]>(() => {
    const summaries = summarizePlanItems(me as StudentMe, lang);
    const rows = summaries
      .filter((item) => {
        if (item.kind === "catalog") {
          return item.bucketType === "ERG";
        }
        return item.bucketHint === "SUPP_SELECTION";
      })
      .map((item) => ({
        code: item.code,
        title: item.title,
        semester: item.semester ?? 1,
        creditPoints: Number(item.creditPoints ?? 0),
        status: item.status,
        offeredIn: item.offeredIn ?? null,
        attempts: item.attempts ?? undefined,
        maxAttempts: item.maxAttempts ?? null,
        url: item.url ?? null,
        kind: item.kind,
        bucketKey: item.bucketKey ?? null,
        bucketType: item.bucketType ?? null,
      }));

    rows.sort((a, b) => {
      if (a.semester !== b.semester) return a.semester - b.semester;
      return a.title.localeCompare(b.title, undefined, { sensitivity: "base" });
    });
    return rows;
  }, [lang, me]);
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

  const totals = React.useMemo(() => {
    return modules.reduce(
      (acc, item) => {
        acc.modules += 1;
        acc.creditPoints += item.creditPoints;
        acc.custom += item.kind === "custom" ? 1 : 0;
        if (item.status === "passed") {
          acc.passedCreditPoints += item.creditPoints;
        }
        return acc;
      },
      { modules: 0, creditPoints: 0, passedCreditPoints: 0, custom: 0 }
    );
  }, [modules]);

  const progressPct =
    totals.creditPoints > 0
      ? Math.round((totals.passedCreditPoints / totals.creditPoints) * 100)
      : null;

  return (
    <div className="space-y-8">
      <GlowCard maxWidth="7xl">
        <GlowCardContent className="p-6 md:p-10 space-y-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-[0.28em] text-teal-200/70">
                {dict.planner?.supplementaryPage?.eyebrow ??
                  "Supplementary focus"}
              </p>
              <h1 className="text-2xl md:text-3xl font-semibold text-white/90">
                {dict.planner?.sidebar?.items?.supplementary ??
                  "Supplementary modules"}
              </h1>
              <p className="text-sm text-white/60 max-w-2xl">
                {dict.planner?.sidebar?.descriptions?.supplementary ??
                  "Review and adjust supplementary module choices."}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.supplementaryPage?.modulesLabel ?? "Modules"}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {totals.modules}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {withCreditLabel(
                    dict.planner?.supplementaryPage?.creditsLabel ??
                      "Supplementary CP"
                  )}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {totals.creditPoints}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.supplementaryPage?.customLabel ??
                    "Custom modules"}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {totals.custom}
                </div>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {dict.planner?.supplementaryPage?.tag ?? "Selection overview"}
            </Badge>
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {dict.planner?.supplementaryPage?.statusTag ??
                "Synced with plan"}
            </Badge>
            {totals.custom > 0 ? (
              <Badge className="bg-teal-400/20 text-teal-100 border border-teal-300/40">
                {dict.planner?.supplementaryPage?.customTag ??
                  "Custom included"}
              </Badge>
            ) : null}
          </div>

          <div className="rounded-2xl border border-white/10 bg-black/30 p-4 md:p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-white/60">
              <span>
                {dict.planner?.dashboard?.progressLabel ?? "Progress"}
              </span>
              <span className="tabular-nums text-white/80">
                {totals.passedCreditPoints} / {totals.creditPoints}{" "}
                {creditLabelText}
              </span>
            </div>
            <div className="mt-2 h-2 rounded-full bg-white/10 overflow-hidden">
              <div
                className="h-2 rounded-full bg-gradient-to-r from-teal-400/70 via-cyan-300/50 to-emerald-300/60"
                style={{ width: `${progressPct ?? 0}%` }}
              />
            </div>
          </div>
        </GlowCardContent>
      </GlowCard>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-white/90">
              {dict.planner?.supplementaryPage?.listTitle ??
                "Supplementary modules"}
            </h2>
            <p className="text-sm text-white/50">
              {dict.planner?.supplementaryPage?.listHint ??
                "Modules outside your specialization requirements."}
            </p>
          </div>
        </div>

        {modules.length === 0 ? (
          <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-6 text-sm text-white/60">
            {dict.planner?.supplementaryPage?.empty ??
              "No supplementary modules detected yet."}
          </div>
        ) : (
          <div className="space-y-3">
            {modules.map((item) => (
              <EditableModuleItem
                key={`supp-${item.kind}-${item.code}`}
                item={{
                  title: item.title,
                  code: item.code,
                  semester: item.semester,
                  creditPoints: item.creditPoints,
                  status: item.status,
                  planStatus: item.status,
                  offeredIn: item.offeredIn ?? undefined,
                  url: item.url,
                  attempts: item.attempts,
                  maxAttempts: item.maxAttempts ?? null,
                  kind: item.kind,
                  bucketKey: item.bucketKey ?? null,
                  bucketType: item.bucketType ?? null,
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
    </div>
  );
}
