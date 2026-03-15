"use client";

import * as React from "react";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { Badge } from "@/components/ui/badge";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { EditableModuleItem } from "@/components/planner/EditableModuleItem";
import { useStudentMe } from "@/lib/queries/student/profile";
import { summarizePlanItems } from "@/lib/utils/planner";
import type { LanguageProps } from "@/app/i18n/types";
import type { StudentMe } from "@/lib/api/schemas/student";

type PlannerExamsClientProps = LanguageProps & {
  initialMe: StudentMe;
};

type AttemptMeta = {
  count: number;
  lastAttemptNo: number;
  lastExamPeriod: string;
  lastStatus: "passed" | "failed" | "planned";
};

export function PlannerExamsClient({
  dict,
  lang,
  initialMe,
}: PlannerExamsClientProps) {
  const { data } = useStudentMe();
  const me = data ?? initialMe;
  const attempts = me?.plan?.exam_attempts ?? [];
  const [statusFilter, setStatusFilter] = React.useState<
    "all" | "passed" | "failed"
  >("all");
  const [sortKey, setSortKey] = React.useState<"recent" | "attempt" | "period">(
    "recent"
  );

  const attemptMeta = React.useMemo<Record<string, AttemptMeta>>(() => {
    const map: Record<string, AttemptMeta> = {};
    for (const attempt of attempts) {
      const code = attempt.module_ref.code;
      if (!map[code]) {
        map[code] = {
          count: 0,
          lastAttemptNo: 0,
          lastExamPeriod: "",
          lastStatus: "planned",
        };
      }
      map[code].count += 1;
      if (attempt.attempt_no >= map[code].lastAttemptNo) {
        map[code].lastAttemptNo = attempt.attempt_no;
        map[code].lastExamPeriod = attempt.exam_period || "";
        map[code].lastStatus = (attempt.status || "planned") as AttemptMeta["lastStatus"];
      }
    }
    return map;
  }, [attempts]);

  const moduleRows = React.useMemo(() => {
    const summaries = summarizePlanItems(me as StudentMe, lang);
    return summaries.filter(
      (summary) => attemptMeta[summary.code]?.count
    );
  }, [attemptMeta, me, lang]);

  const filtered = React.useMemo(() => {
    const next =
      statusFilter === "all"
        ? moduleRows
        : moduleRows.filter((row) => row.status === statusFilter);
    return next.slice().sort((a, b) => {
      if (sortKey === "attempt") {
        return (attemptMeta[b.code]?.lastAttemptNo ?? 0) - (attemptMeta[a.code]?.lastAttemptNo ?? 0);
      }
      if (sortKey === "period") {
        return (attemptMeta[b.code]?.lastExamPeriod || "").localeCompare(
          attemptMeta[a.code]?.lastExamPeriod || ""
        );
      }
      const periodCompare = (attemptMeta[b.code]?.lastExamPeriod || "").localeCompare(
        attemptMeta[a.code]?.lastExamPeriod || ""
      );
      if (periodCompare !== 0) return periodCompare;
      return (attemptMeta[b.code]?.lastAttemptNo ?? 0) - (attemptMeta[a.code]?.lastAttemptNo ?? 0);
    });
  }, [moduleRows, statusFilter, sortKey, attemptMeta]);

  const stats = React.useMemo(() => {
    const total = attempts.length;
    const passed = attempts.filter((row) => row.status === "passed").length;
    const failed = attempts.filter((row) => row.status === "failed").length;
    const uniqueModules = new Set(attempts.map((row) => row.module_ref.code)).size;
    return { total, passed, failed, uniqueModules };
  }, [attempts]);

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

  return (
    <div className="space-y-8">
      <GlowCard maxWidth="7xl">
        <GlowCardContent className="p-6 md:p-10 space-y-6">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-[0.32em] text-teal-200/70">
                {dict.planner?.sidebar?.items?.exams ?? "Exams"}
              </p>
              <h1 className="text-2xl md:text-3xl font-semibold text-white/90">
                {dict.planner?.sidebar?.items?.exams ?? "Exams"}
              </h1>
              <p className="text-sm text-white/60 max-w-2xl">
                {dict.planner?.sidebar?.descriptions?.exams ??
                  "Review your exam attempts and status history."}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.examsPage?.statsTotal ?? "Total attempts"}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {stats.total}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.examsPage?.statsPassed ?? "Passed"}
                </div>
                <div className="text-lg font-semibold text-emerald-200 tabular-nums">
                  {stats.passed}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.examsPage?.statsFailed ?? "Failed"}
                </div>
                <div className="text-lg font-semibold text-rose-200 tabular-nums">
                  {stats.failed}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
                <div className="text-xs text-white/50">
                  {dict.planner?.examsPage?.statsModules ?? "Modules"}
                </div>
                <div className="text-lg font-semibold text-white/90 tabular-nums">
                  {stats.uniqueModules}
                </div>
              </div>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {dict.planner?.dashboard?.progressLabel ?? "Snapshot"}
            </Badge>
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {me?.profile?.po_code || "PO"}
            </Badge>
            {me?.profile?.specialization_code ? (
              <Badge className="bg-teal-400/20 text-teal-100 border border-teal-300/40">
                {me.profile.specialization_code}
              </Badge>
            ) : null}
          </div>
        </GlowCardContent>
      </GlowCard>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
          <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
            <div>
              <h2 className="text-lg font-semibold text-white/90">
                {dict.planner?.examsPage?.historyTitle ?? "Exam attempts"}
              </h2>
            <p className="text-sm text-white/50">
              {dict.planner?.examsPage?.historyHint ??
                "Track attempt outcomes and periods for each module."}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <ToggleGroup
              type="single"
              value={statusFilter}
              onValueChange={(value) =>
                setStatusFilter((value as typeof statusFilter) || "all")
              }
              variant="outline"
              size="sm"
              spacing={0}
              className="text-white/80 [&_[data-slot=toggle-group-item]]:text-white/80 [&_[data-state=on]]:text-white"
            >
              <ToggleGroupItem value="all">
                {dict.planner?.examsPage?.filterAll ?? "All"}
              </ToggleGroupItem>
              <ToggleGroupItem value="passed">
                {dict.planner?.examsPage?.filterPassed ?? "Passed"}
              </ToggleGroupItem>
              <ToggleGroupItem value="failed">
                {dict.planner?.examsPage?.filterFailed ?? "Failed"}
              </ToggleGroupItem>
            </ToggleGroup>
            <ToggleGroup
              type="single"
              value={sortKey}
              onValueChange={(value) =>
                setSortKey((value as typeof sortKey) || "recent")
              }
              variant="outline"
              size="sm"
              spacing={0}
              className="text-white/80 [&_[data-slot=toggle-group-item]]:text-white/80 [&_[data-state=on]]:text-white"
            >
              <ToggleGroupItem value="recent">
                {dict.planner?.examsPage?.sortRecent ?? "Recent"}
              </ToggleGroupItem>
              <ToggleGroupItem value="attempt">
                {dict.planner?.examsPage?.sortAttempt ?? "Attempt #"}
              </ToggleGroupItem>
              <ToggleGroupItem value="period">
                {dict.planner?.examsPage?.sortPeriod ?? "Period"}
              </ToggleGroupItem>
            </ToggleGroup>
          </div>
        </div>

        {filtered.length === 0 ? (
          <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4 text-sm text-white/60">
            {dict.planner?.examsPage?.empty ?? "No exam attempts recorded yet."}
          </div>
        ) : (
          <div className="space-y-3">
            {filtered.map((row) => (
              <EditableModuleItem
                key={`${row.kind}-${row.code}`}
                item={{
                  title: row.title,
                  code: row.code,
                  semester: row.semester,
                  creditPoints: row.creditPoints,
                  status: row.status,
                  planStatus: row.planStatus,
                  offeredIn: row.offeredIn ?? undefined,
                  url: row.url ?? null,
                  attempts: attemptMeta[row.code]?.count ?? row.attempts,
                  maxAttempts: row.maxAttempts ?? null,
                  kind: row.kind,
                  bucketKey: row.bucketKey ?? null,
                  bucketType: row.bucketType ?? null,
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
