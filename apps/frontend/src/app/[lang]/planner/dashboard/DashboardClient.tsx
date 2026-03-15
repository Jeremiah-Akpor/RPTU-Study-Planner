"use client";

import * as React from "react";
import type { StudentMe } from "@/lib/api/schemas/student";
import type { Dict, Lang } from "@/app/i18n/types";
import { PlannerShell } from "@/components/planner/PlannerShell";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EditableModuleItem } from "@/components/planner/EditableModuleItem";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Header } from "@/components/ui/header";
import { summarizePlanItems } from "@/lib/utils/planner";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";

type DashboardClientProps = {
  me: StudentMe;
  dict: Dict;
  lang: Lang;
};

function formatCp(value: number | null | undefined, label: string) {
  if (value == null) return "—";
  return `${value} ${label}`;
}

function sumPlannedCp(me: StudentMe) {
  const items = me.plan.items ?? [];
  const catalog = me.plan.catalog ?? {};
  const custom = me.plan.custom ?? {};
  const seen = new Set<string>();
  let sum = 0;
  for (const item of items) {
    const key = `${item.ref.kind}:${item.ref.code}`;
    if (seen.has(key)) continue;
    seen.add(key);
    if (item.ref.kind === "catalog") {
      sum += catalog[item.ref.code]?.credit_points ?? 0;
    } else {
      sum += custom[item.ref.code]?.credit_points ?? 0;
    }
  }
  return sum;
}

type ModuleCategory =
  | "all"
  | "specialization"
  | "supplementary"
  | "compulsory";
type StatusFilter = "all" | "planned" | "passed" | "failed";

function normalizeBucketType(value?: string | null) {
  return (value ?? "").trim().toUpperCase();
}

function classifyModuleCategory(
  entry: {
    area?: string | null;
    bucket?: string | null;
    parent_bucket?: string | null;
    module_type?: string | null;
    bucket_hint?: string | null;
  },
  buckets: StudentMe["plan"]["buckets"]
): ModuleCategory | "other" {
  const bucketType = normalizeBucketType(
    buckets[entry.bucket ?? ""]?.bucket_type ??
      buckets[entry.parent_bucket ?? ""]?.bucket_type ??
      entry.area ??
      entry.module_type ??
      entry.bucket_hint ??
      ""
  );

  if (bucketType.includes("VERT") || bucketType.includes("SPECIAL")) {
    return "specialization";
  }
  if (bucketType.includes("ERG") || bucketType.includes("SUPP")) {
    return "supplementary";
  }
  if (
    bucketType.includes("CORE") ||
    bucketType.includes("COMPUL") ||
    bucketType.includes("THESIS") ||
    bucketType.includes("MANDATORY")
  ) {
    return "compulsory";
  }

  return "other";
}

export function DashboardClient({ me, dict, lang }: DashboardClientProps) {
  const dash = dict.planner.dashboard;
  const { creditLabelText } = usePlannerSettings();
  const plannedCp = sumPlannedCp(me);
  const requiredCp = me.profile.required_total_credit_points ?? null;
  const earnedCp = me.profile.earned_credit_points ?? 0;
  const remainingCp =
    requiredCp != null ? Math.max(0, requiredCp - earnedCp) : null;
  const progressPct =
    requiredCp && requiredCp > 0
      ? Math.min(100, Math.round((earnedCp / requiredCp) * 100))
      : null;
  const plannedPct =
    requiredCp && requiredCp > 0
      ? Math.min(100, Math.round((plannedCp / requiredCp) * 100))
      : null;

  const upcoming = summarizePlanItems(me, lang)
    .slice()
    .sort((a, b) => a.semester - b.semester)
    .slice(0, 5)
    .map((item) => {
      const moduleType = classifyModuleCategory(
        {
          area: item.kind === "catalog" ? item.moduleType ?? null : null,
          bucket: item.bucketKey ?? null,
          parent_bucket: null,
          module_type: item.kind === "custom" ? item.moduleType ?? null : null,
          bucket_hint: item.kind === "custom" ? item.bucketHint ?? null : null,
        },
        me.plan.buckets ?? {}
      );
      return {
        code: item.code,
        title: item.title,
        semester: item.semester,
        creditPoints: item.creditPoints,
        url: item.url ?? null,
        kind: item.kind,
        planStatus: item.planStatus,
        status: item.status,
        moduleType,
        attempts: item.attempts ?? 0,
        maxAttempts: item.maxAttempts ?? null,
        bucketKey: item.bucketKey ?? null,
        bucketType: item.bucketType ?? null,
      };
    });
  const selectedCatalogCodes = React.useMemo(() => {
    const items = me.plan.items ?? [];
    const seen = new Set<string>();
    for (const item of items) {
      if (item.ref.kind === "catalog") {
        seen.add(item.ref.code);
      }
    }
    return Array.from(seen);
  }, [me.plan.items]);
  const selectedCustomCodes = React.useMemo(() => {
    const items = me.plan.items ?? [];
    const seen = new Set<string>();
    for (const item of items) {
      if (item.ref.kind === "custom") {
        seen.add(item.ref.code);
      }
    }
    return Array.from(seen);
  }, [me.plan.items]);
  const [moduleFilter, setModuleFilter] =
    React.useState<ModuleCategory>("all");
  const [statusFilter, setStatusFilter] =
    React.useState<StatusFilter>("all");

  const filteredUpcoming = upcoming.filter((item) => {
    const matchesModule =
      moduleFilter === "all" ||
      (item.moduleType !== "other" && item.moduleType === moduleFilter);
    const matchesStatus =
      statusFilter === "all" || item.status === statusFilter;
    return matchesModule && matchesStatus;
  });

  return (
    <PlannerShell dict={dict} lang={lang} usePlasma={false}>
      <div className="flex flex-col gap-6">
        <Card>
          <CardHeader>
            <Header title={me.profile.name} subtitle={dict.planner.subtitle} />
          </CardHeader>
          
          <CardContent className="flex flex-wrap gap-2 text-xs">
            <span className="rounded-full border border-border/60 bg-muted/60 px-3 py-1 text-muted-foreground">
              {me.profile.program_code || "—"}
            </span>
            <span className="rounded-full border border-border/60 bg-muted/60 px-3 py-1 text-muted-foreground">
              {me.profile.po_code || "—"}
            </span>
            <span className="rounded-full border border-border/60 bg-muted/60 px-3 py-1 text-muted-foreground">
              {me.profile.specialization_code || "—"}
            </span>
          </CardContent>
        </Card>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Card>
            <CardHeader>
              <CardDescription>
                {dash.earnedCredits.replace("CP", creditLabelText)}
              </CardDescription>
              <CardTitle className="text-2xl">
                {formatCp(earnedCp, creditLabelText)}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              {dash.requiredLabel.replace("CP", creditLabelText)}:{" "}
              {formatCp(requiredCp, creditLabelText)}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardDescription>
                {dash.plannedLabel.replace("CP", creditLabelText)}
              </CardDescription>
              <CardTitle className="text-2xl">
                {formatCp(plannedCp, creditLabelText)}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              {dash.progressLabel}
              {plannedPct != null ? ` · ${plannedPct}%` : ""}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardDescription>
                {dash.remainingLabel.replace("CP", creditLabelText)}
              </CardDescription>
              <CardTitle className="text-2xl">
                {formatCp(remainingCp, creditLabelText)}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              {dash.currentSemesterLabel}: {me.profile.current_semester}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardDescription>{dash.examAttempts}</CardDescription>
              <CardTitle className="text-2xl">
                {me.plan.exam_attempts.length}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              {dash.examAttemptsHint}
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>{dash.progressLabel}</CardTitle>
            <CardDescription>
              {dash.requiredLabel.replace("CP", creditLabelText)}:{" "}
              {formatCp(requiredCp, creditLabelText)}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>
                {dash.earnedCredits.replace("CP", creditLabelText)}:{" "}
                {formatCp(earnedCp, creditLabelText)}
              </span>
              <span>
                {progressPct != null ? `${progressPct}%` : "—"}
              </span>
            </div>
            <div className="mt-2 h-2 rounded-full bg-border/70 overflow-hidden">
              <div
                className="h-2 rounded-full bg-gradient-to-r from-teal-400/70 via-cyan-300/50 to-emerald-300/60"
                style={{ width: `${progressPct ?? 0}%` }}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="gap-3 md:flex-row md:items-center md:justify-between">
            <div className="space-y-1">
              <CardTitle>{dash.moduleSnapshotTitle}</CardTitle>
              <CardDescription>{dash.moduleSnapshotHint}</CardDescription>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Select value={moduleFilter} onValueChange={(v) => setModuleFilter(v as ModuleCategory)}>
                <SelectTrigger className="w-[210px]" size="sm">
                  <SelectValue placeholder={dash.filterLabels.moduleType} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">
                    {dash.filterLabels.allModules}
                  </SelectItem>
                  <SelectItem value="specialization">
                    {dash.filterLabels.specialization}
                  </SelectItem>
                  <SelectItem value="supplementary">
                    {dash.filterLabels.supplementary}
                  </SelectItem>
                  <SelectItem value="compulsory">
                    {dash.filterLabels.compulsory}
                  </SelectItem>
                </SelectContent>
              </Select>
              <Select value={statusFilter} onValueChange={(v) => setStatusFilter(v as StatusFilter)}>
                <SelectTrigger className="w-[170px]" size="sm">
                  <SelectValue placeholder={dash.filterLabels.status} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">
                    {dash.filterLabels.allStatuses}
                  </SelectItem>
                  <SelectItem value="planned">
                    {dash.statusOptions.planned}
                  </SelectItem>
                  <SelectItem value="passed">
                    {dash.statusOptions.passed}
                  </SelectItem>
                  <SelectItem value="failed">
                    {dash.statusOptions.failed}
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {filteredUpcoming.length === 0 ? (
              <div className="text-sm text-muted-foreground">
                {dash.noPlannedModules}
              </div>
            ) : (
              <div className="space-y-3">
                {filteredUpcoming.map((item) => (
                  <EditableModuleItem
                    key={`${item.kind}-${item.code}`}
                    item={item}
                    dict={dict}
                    lang={lang}
                    poCode={me.profile.po_code ?? null}
                    specializationCode={me.profile.specialization_code ?? null}
                    startingSemester={me.profile.starting_semester ?? null}
                    targetSemesters={me.profile.target_semesters ?? null}
                    buckets={me.plan.buckets ?? {}}
                    selectedCatalogCodes={selectedCatalogCodes}
                    selectedCustomCodes={selectedCustomCodes}
                  />
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </PlannerShell>
  );
}
