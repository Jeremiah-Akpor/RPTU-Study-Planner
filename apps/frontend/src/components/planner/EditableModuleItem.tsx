"use client";

import * as React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ModuleItem } from "@/components/planner/ModuleItem";
import {
  applyModuleReplacement,
  createExamAttempt,
  getCustomModules,
  getRuleset,
  resetExamAttempts,
  updatePlanItem,
} from "@/lib/api/client/student";
import { getSpecializationDetail } from "@/lib/api/client/specialization";
import { getSupplementaryOptions } from "@/lib/api/client/supplementary";
import { GlowCard, GlowCardContent } from "../ui/cards/glowCard";
import type { Dict, Lang } from "@/app/i18n/types";
import type { StudentMe } from "@/lib/api/schemas/student";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";

export type EditableModuleItemData = {
  title: string;
  code: string;
  semester: number;
  creditPoints: number;
  status: "passed" | "failed" | "planned";
  planStatus: "passed" | "failed" | "planned";
  offeredIn?: string | null;
  moduleType?: string | null;
  url?: string | null;
  attempts?: number;
  maxAttempts?: number | null;
  kind: "catalog" | "custom";
  bucketKey?: string | null;
  bucketType?: string | null;
};

type EditableModuleItemProps = {
  item: EditableModuleItemData;
  dict: Dict;
  lang?: Lang;
  poCode?: string | null;
  specializationCode?: string | null;
  startingSemester?: string | null;
  targetSemesters?: number | null;
  buckets?: StudentMe["plan"]["buckets"];
  selectedCatalogCodes?: string[];
  selectedCustomCodes?: string[];
};

export function EditableModuleItem({
  item,
  dict,
  lang = "en",
  poCode,
  specializationCode,
  startingSemester,
  targetSemesters,
  buckets,
  selectedCatalogCodes,
  selectedCustomCodes,
}: EditableModuleItemProps) {
  const qc = useQueryClient();
  const updatePlanMutation = useMutation({
    mutationFn: ({
      kind,
      code,
      payload,
    }: {
      kind: "catalog" | "custom";
      code: string;
      payload: { semester?: number; status?: "planned" | "passed" | "failed" };
    }) => updatePlanItem(kind, code, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
  const createAttemptMutation = useMutation({
    mutationFn: createExamAttempt,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
  const resetAttemptsMutation = useMutation({
    mutationFn: ({ kind, code }: { kind: "catalog" | "custom"; code: string }) =>
      resetExamAttempts(kind, code),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
  const applyReplacementMutation = useMutation({
    mutationFn: applyModuleReplacement,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });

  const [isOpen, setIsOpen] = React.useState(false);
  const [planSemester, setPlanSemester] = React.useState<string>("");
  const [planStatus, setPlanStatus] = React.useState<
    "planned" | "passed" | "failed"
  >("planned");
  const [localItem, setLocalItem] =
    React.useState<EditableModuleItemData>(item);
  const [attemptNo, setAttemptNo] = React.useState<string>("");
  const [attemptStatus, setAttemptStatus] = React.useState<"passed" | "failed">(
    "failed"
  );
  const [examPeriodYear, setExamPeriodYear] = React.useState<string>("");
  const [examPeriodTerm, setExamPeriodTerm] = React.useState<string>("");
  const [formError, setFormError] = React.useState<string | null>(null);
  const [attemptError, setAttemptError] = React.useState<string | null>(null);
  const [replacementError, setReplacementError] = React.useState<string | null>(
    null
  );
  const [replacementViolations, setReplacementViolations] = React.useState<
    Array<{ severity: string; message: string }>
  >([]);
  const [replacementBucket, setReplacementBucket] = React.useState<string>("");
  const [replacementModule, setReplacementModule] = React.useState<string>("");
  const [confirmIrreversible, setConfirmIrreversible] = React.useState(false);
  const { creditLabelText } = usePlannerSettings();
  const selectedCatalogSet = React.useMemo(
    () => new Set(selectedCatalogCodes ?? []),
    [selectedCatalogCodes]
  );
  const selectedCustomSet = React.useMemo(
    () => new Set(selectedCustomCodes ?? []),
    [selectedCustomCodes]
  );
  const currentYear = new Date().getFullYear();
  const startYear = React.useMemo(() => {
    const match = startingSemester?.match(/\d{4}/);
    if (!match) return currentYear;
    const parsed = Number(match[0]);
    return Number.isFinite(parsed) ? parsed : currentYear;
  }, [startingSemester, currentYear]);
  const startTerm = React.useMemo(() => {
    const match = startingSemester?.match(/(WS|SS)/);
    return match?.[1] ?? null;
  }, [startingSemester]);
  const yearOptions = React.useMemo(() => {
    const lastYearOffset =
      typeof targetSemesters === "number" && targetSemesters > 0
        ? startTerm === "WS"
          ? Math.floor(targetSemesters / 2)
          : Math.floor((targetSemesters - 1) / 2)
        : 0;
    const endYear = Math.max(currentYear + 1, startYear + lastYearOffset);
    const years: number[] = [];
    for (let year = startYear; year <= endYear; year += 1) {
      years.push(year);
    }
    return years;
  }, [currentYear, startYear, startTerm, targetSemesters]);
  const maxPlannedSemester =
    typeof targetSemesters === "number" && targetSemesters > 0
      ? targetSemesters
      : null;
  const selectClassName =
    "h-9 w-full rounded-md border border-white/10 bg-slate-900 px-3 text-sm text-white";
  const optionClassName = "bg-slate-900 text-white";

  const attemptLabel =
    typeof localItem.attempts === "number"
      ? `${localItem.attempts}${localItem.maxAttempts ? ` / ${localItem.maxAttempts}` : ""}`
      : null;

  React.useEffect(() => {
    if (!isOpen) return;
    setPlanSemester(String(localItem.semester ?? 1));
    setPlanStatus(localItem.status);
    setAttemptNo(String((localItem.attempts ?? 0) + 1));
    setAttemptStatus("failed");
    setExamPeriodYear("");
    setExamPeriodTerm("");
    setFormError(null);
    setAttemptError(null);
    setReplacementError(null);
    setReplacementViolations([]);
    setConfirmIrreversible(false);
  }, [isOpen, localItem]);

  React.useEffect(() => {
    setLocalItem(item);
  }, [item]);

  React.useEffect(() => {
    if (!isOpen) return;
    setAttemptError(null);
  }, [isOpen, attemptNo, attemptStatus, examPeriodYear, examPeriodTerm]);

  React.useEffect(() => {
    if (!isOpen) return;
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        closeDialog();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [isOpen]);

  const closeDialog = () => setIsOpen(false);

  const rulesetQuery = useQuery({
    queryKey: ["ruleset", poCode],
    queryFn: () => getRuleset(poCode ?? ""),
    enabled: Boolean(poCode),
    staleTime: 5 * 60 * 1000,
  });

  const matchingReplacementRules = React.useMemo(() => {
    if (!localItem.bucketKey || localItem.kind !== "catalog") return [];
    const rules = rulesetQuery.data?.exam_rules ?? [];
    return rules.filter(
      (rule) =>
        rule.kind === "REPLACEMENT" &&
        rule.replacement_from_bucket_key &&
        rule.replacement_to_bucket_key &&
        rule.replacement_from_bucket_key.toLowerCase() ===
          localItem.bucketKey?.toLowerCase()
    );
  }, [localItem.bucketKey, localItem.kind, rulesetQuery.data]);

  const fromBucketType =
    localItem.bucketType ??
    (localItem.bucketKey
      ? buckets?.[localItem.bucketKey]?.bucket_type ?? null
      : null);
  const showReplacement =
    localItem.kind === "catalog" &&
    Boolean(localItem.bucketKey) &&
    (fromBucketType === "VERT" || fromBucketType === "ERG") &&
    matchingReplacementRules.length > 0;

  const replacementBuckets = React.useMemo(() => {
    const seen = new Set<string>();
    const result: string[] = [];
    for (const rule of matchingReplacementRules) {
      const key = rule.replacement_to_bucket_key ?? "";
      const toType = key ? buckets?.[key]?.bucket_type ?? null : null;
      if (toType && !["VERT", "ERG"].includes(toType)) continue;
      if (!key || seen.has(key)) continue;
      seen.add(key);
      result.push(key);
    }
    return result;
  }, [matchingReplacementRules, buckets]);

  React.useEffect(() => {
    if (!isOpen) return;
    if (replacementBuckets.length === 0) {
      setReplacementBucket("");
      setReplacementModule("");
      return;
    }
    setReplacementBucket((prev) =>
      prev && replacementBuckets.includes(prev) ? prev : replacementBuckets[0]
    );
  }, [isOpen, replacementBuckets]);

  React.useEffect(() => {
    if (!isOpen) return;
    setReplacementModule("");
  }, [isOpen, replacementBucket]);

  const replacementBucketType = replacementBucket
    ? buckets?.[replacementBucket]?.bucket_type ?? null
    : null;

  const specializationQuery = useQuery({
    queryKey: ["specialization-detail", specializationCode],
    queryFn: () => getSpecializationDetail(specializationCode ?? ""),
    enabled: Boolean(isOpen && specializationCode && replacementBucketType === "VERT"),
  });

  const supplementaryQuery = useQuery({
    queryKey: ["supplementary-options", poCode, specializationCode],
    queryFn: () =>
      getSupplementaryOptions({
        po_version_code: poCode ?? "",
        specialization_code: specializationCode ?? "",
      }),
    enabled: Boolean(
      isOpen && poCode && specializationCode && replacementBucketType === "ERG"
    ),
  });
  const customModulesQuery = useQuery({
    queryKey: ["student.custom-modules"],
    queryFn: getCustomModules,
    enabled: Boolean(isOpen && replacementBucketType === "ERG"),
  });

  const replacementRule = matchingReplacementRules.find(
    (rule) => rule.replacement_to_bucket_key === replacementBucket
  );
  const replacementParams = replacementRule?.params_jsonb ?? {};
  const transferExamState = Boolean(
    replacementParams.transfer_exam_state ?? true
  );
  const requiresApproval = Boolean(replacementParams.requires_approval ?? false);
  const irreversible = Boolean(replacementParams.irreversible ?? false);

  const replacementModules = React.useMemo(() => {
    if (replacementBucketType === "VERT") {
      return (specializationQuery.data?.modules ?? [])
        .filter((mod) => mod.code !== localItem.code)
        .filter((mod) => !selectedCatalogSet.has(mod.code))
        .map((mod) => ({
          code: mod.code,
          name_de: mod.name_de,
          name_en: mod.name_en,
          kind: "catalog" as const,
        }));
    }
    if (replacementBucketType === "ERG") {
      const supplementary = (supplementaryQuery.data?.modules ?? [])
        .filter((mod) => mod.code !== localItem.code)
        .filter((mod) => !selectedCatalogSet.has(mod.code))
        .map((mod) => ({
          code: mod.code,
          name_de: mod.name_de,
          name_en: mod.name_en,
          kind: "catalog" as const,
        }));
      const custom = (customModulesQuery.data ?? [])
        .filter((mod) => (mod.bucket_hint || "").trim() === "SUPP_SELECTION")
        .filter((mod) => mod.code !== localItem.code)
        .filter((mod) => !selectedCustomSet.has(mod.code))
        .map((mod) => ({
          code: mod.code,
          name_de: mod.title,
          name_en: mod.title,
          kind: "custom" as const,
        }));
      return [...supplementary, ...custom];
    }
    return [];
  }, [
    replacementBucketType,
    localItem.code,
    selectedCatalogSet,
    selectedCustomSet,
    specializationQuery.data,
    supplementaryQuery.data,
    customModulesQuery.data,
  ]);

  const onApplyReplacement = async () => {
    setReplacementError(null);
    setReplacementViolations([]);
    if (!replacementModule) {
      setReplacementError(
        dict.planner.dashboard?.replacementSelectError ??
          "Select a replacement module."
      );
      return;
    }
    try {
      const result = await applyReplacementMutation.mutateAsync({
        from_module_code: localItem.code,
        to_module_code: replacementModule,
      });
      if (!result.ok) {
        const violations = result.validation?.violations ?? [];
        if (Array.isArray(violations) && violations.length > 0) {
          setReplacementViolations(
            violations
              .map(
                (v: {
                  severity?: string;
                  message?: string;
                  message_en?: string;
                  message_de?: string;
                }) => {
                  const severity = (v.severity || "error").toString().toLowerCase();
                  const message =
                    v.message ||
                    (lang === "de" ? v.message_de : v.message_en) ||
                    v.message_en ||
                    v.message_de ||
                    "Validation failed.";
                  return { severity, message };
                }
              )
              .filter((v) => v.message)
          );
          setReplacementError(
            dict.planner.dashboard?.replacementValidationError ??
              "Replacement failed validation."
          );
        } else {
          setReplacementError(
            dict.planner.dashboard?.replacementValidationError ??
              "Replacement failed validation."
          );
        }
        return;
      }
      closeDialog();
    } catch (err) {
      setReplacementError(
        err instanceof Error ? err.message : "Replacement failed."
      );
    }
  };

  const onSaveAll = async () => {
    setFormError(null);
    setAttemptError(null);
    const semester = Number(planSemester);
    if (!Number.isFinite(semester) || semester <= 0) {
      setFormError("Semester must be a positive number.");
      return;
    }
    if (maxPlannedSemester && semester > maxPlannedSemester) {
      setFormError(
        `Planned semester must be between 1 and ${maxPlannedSemester}.`
      );
      return;
    }

    const hasAttemptInput =
      attemptNo.trim().length > 0 ||
      attemptStatus ||
      examPeriodYear.trim().length > 0 ||
      examPeriodTerm.trim().length > 0;
    const normalizedExamPeriod = `${examPeriodYear}${examPeriodTerm}`
      .trim()
      .toUpperCase();
    if (hasAttemptInput && localItem.status !== "passed") {
      const attempt = Number(attemptNo);
      if (!Number.isFinite(attempt) || attempt <= 0) {
        setAttemptError("Attempt number must be a positive number.");
        return;
      }
      if (!normalizedExamPeriod) {
        setAttemptError("Exam period is required.");
        return;
      }
    }

    const derivedStatus =
      localItem.status === "passed"
        ? "passed"
        : hasAttemptInput && attemptStatus === "passed"
          ? "passed"
          : hasAttemptInput && attemptStatus === "failed"
            ? "failed"
            : planStatus;

    try {
      await updatePlanMutation.mutateAsync({
        kind: localItem.kind,
        code: localItem.code,
        payload: { semester, status: derivedStatus },
      });
      if (hasAttemptInput && localItem.status !== "passed") {
        await createAttemptMutation.mutateAsync({
          ref: { kind: localItem.kind, code: localItem.code },
          exam_period: normalizedExamPeriod,
          attempt_no: Number(attemptNo),
          status: attemptStatus,
        });
      }
      setPlanStatus(derivedStatus);
      setLocalItem((prev) => ({
        ...prev,
        semester,
        status: derivedStatus,
        planStatus: derivedStatus,
        attempts:
          hasAttemptInput && prev.status !== "passed"
            ? Number(attemptNo)
            : prev.attempts,
      }));
      closeDialog();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Update failed.");
    }
  };

  const onResetAttempts = async () => {
    const msg =
      dict.planner.dashboard?.resetAttemptsConfirm ??
      "Reset all attempts for this module?";
    if (!window.confirm(msg)) return;
    await resetAttemptsMutation.mutateAsync({
      kind: localItem.kind,
      code: localItem.code,
    });
    setLocalItem((prev) => ({ ...prev, attempts: 0 }));
    closeDialog();
  };

  return (
    <>
      <ModuleItem
        title={localItem.title}
        code={localItem.code}
        semester={localItem.semester}
        creditPoints={localItem.creditPoints}
        status={localItem.status}
        dict={dict}
        url={localItem.url}
        attempts={localItem.attempts}
        maxAttempts={localItem.maxAttempts}
        offeredIn={localItem.offeredIn}
        moduleType={localItem.moduleType}
        isCustom={localItem.kind === "custom"}
        onClick={() => setIsOpen(true)}
      />

      {isOpen ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-4 py-8"
          onClick={closeDialog}
        >
          <div onClick={(event) => event.stopPropagation()} className="w-full">
            <GlowCard maxWidth="xl" scrollable>
            <GlowCardContent className="space-y-6 text-white py-6">
            <div>
              <div className="text-sm uppercase tracking-[0.2em] text-teal-200/70">
                {localItem.code}
              </div>
              <div className="text-xl font-semibold text-white/90">
                {localItem.title}
              </div>
              <div className="mt-3 flex flex-wrap gap-2 text-xs text-white/70">
                <Badge className="bg-white/10 text-white/80 border border-white/15">
                  {dict.planner.dashboard.moduleLabels.semester}{" "}
                  {localItem.semester}
                </Badge>
                <Badge className="bg-white/10 text-white/80 border border-white/15">
                  {localItem.creditPoints} {creditLabelText}
                </Badge>
                <Badge className="bg-white/10 text-white/80 border border-white/15">
                  {dict.planner.dashboard.statusLabel}:{" "}
                  {dict.planner.dashboard.statusOptions[localItem.planStatus]}
                </Badge>
                {attemptLabel ? (
                  <Badge className="bg-white/10 text-white/80 border border-white/15">
                    {dict.planner.dashboard.moduleLabels.attempts}{" "}
                    {attemptLabel}
                  </Badge>
                ) : null}
              </div>
            </div>

            <div className="mt-6 space-y-4">
              <div className="text-xs uppercase tracking-widest text-white/50">
                {dict.planner.dashboard.planStatusTitle}
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor={`plan-semester-${localItem.code}`}>
                    {dict.planner.dashboard.plannedSemesterLabel}
                  </Label>
                  <Input
                    id={`plan-semester-${localItem.code}`}
                    type="number"
                    min={1}
                    max={maxPlannedSemester ?? undefined}
                    value={planSemester}
                    onChange={(event) => setPlanSemester(event.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor={`plan-status-${localItem.code}`}>
                    {dict.planner.dashboard.statusLabel} {lang === "de" ? "(automatisch aus Prüfungsergebnis)" : "(auto from exam result)"}
                  </Label>
                  <div
                    id={`plan-status-${localItem.code}`}
                    className="flex h-9 items-center rounded-md border border-white/10 bg-white/5 px-3 text-sm text-white"
                  >
                    {dict.planner.dashboard.statusOptions[planStatus]}
                  </div>
                </div>
              </div>
              {formError ? (
                <div className="text-xs text-rose-300">{formError}</div>
              ) : null}
              
            </div>

            <div className="mt-8 space-y-4">
              <div className="text-xs uppercase tracking-widest text-white/50">
                {dict.planner.dashboard.examAttemptTitle}
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor={`attempt-no-${localItem.code}`}>
                    {dict.planner.dashboard.attemptNumberLabel}
                  </Label>
                  <Input
                    id={`attempt-no-${localItem.code}`}
                    type="number"
                    min={1}
                    max={localItem.maxAttempts || 3}
                    value={attemptNo}
                    onChange={(event) => setAttemptNo(event.target.value)}
                    disabled={localItem.status === "passed"}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor={`attempt-status-${localItem.code}`}>
                    {dict.planner.dashboard.resultLabel}
                  </Label>
                  <select
                    id={`attempt-status-${localItem.code}`}
                    value={attemptStatus}
                    onChange={(event) =>
                      setAttemptStatus(
                        event.target.value as typeof attemptStatus
                      )
                    }
                    disabled={localItem.status === "passed"}
                    className={selectClassName}
                  >
                    <option value="failed" className={optionClassName}>
                      {dict.planner.dashboard.attemptStatusOptions.failed}
                    </option>
                    <option value="passed" className={optionClassName}>
                      {dict.planner.dashboard.attemptStatusOptions.passed}
                    </option>
                  </select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor={`exam-period-year-${localItem.code}`}>
                    {dict.planner.dashboard.examPeriodLabel}
                  </Label>
                  <div className="grid grid-cols-2 gap-2">
                    <div className="space-y-1">
                      <Label
                        htmlFor={`exam-period-year-${localItem.code}`}
                        className="text-xs text-white/60"
                      >
                        Year
                      </Label>
                      <select
                        id={`exam-period-year-${localItem.code}`}
                        value={examPeriodYear}
                        onChange={(event) => {
                          setExamPeriodYear(event.target.value);
                          setAttemptError(null);
                        }}
                        disabled={localItem.status === "passed"}
                        className={selectClassName}
                      >
                        <option value="" className={optionClassName}>
                          YYYY
                        </option>
                        {yearOptions.map((year) => (
                          <option
                            key={year}
                            value={String(year)}
                            className={optionClassName}
                          >
                            {year}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="space-y-1">
                      <Label
                        htmlFor={`exam-period-term-${localItem.code}`}
                        className="text-xs text-white/60"
                      >
                        Semester
                      </Label>
                      <select
                        id={`exam-period-term-${localItem.code}`}
                        value={examPeriodTerm}
                        onChange={(event) => {
                          setExamPeriodTerm(event.target.value);
                          setAttemptError(null);
                        }}
                        disabled={localItem.status === "passed"}
                        className={selectClassName}
                      >
                        <option value="WS" className={optionClassName}>
                          WS
                        </option>
                        <option value="SS" className={optionClassName}>
                          SS
                        </option>
                      </select>
                    </div>
                  </div>
                </div>
              </div>
              {attemptError ? (
                <div className="text-xs text-rose-300">{attemptError}</div>
              ) : null}
            </div>

            {showReplacement && replacementBuckets.length > 0 ? (
              <div className="mt-8 space-y-4">
                <div className="text-xs uppercase tracking-widest text-white/50">
                  {dict.planner.dashboard?.replacementTitle ?? "Replacement"}
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor={`replacement-bucket-${localItem.code}`}>
                      {dict.planner.dashboard?.replacementBucketLabel ??
                        "Replace to bucket"}
                    </Label>
                    <select
                      id={`replacement-bucket-${localItem.code}`}
                      value={replacementBucket}
                      onChange={(event) =>
                        setReplacementBucket(event.target.value)
                      }
                      className={selectClassName}
                    >
                      {replacementBuckets.map((bucketKey) => (
                        <option
                          key={bucketKey}
                          value={bucketKey}
                          className={optionClassName}
                        >
                          {bucketKey}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor={`replacement-module-${localItem.code}`}>
                      {dict.planner.dashboard?.replacementModuleLabel ??
                        "Replace with module"}
                    </Label>
                    <select
                      id={`replacement-module-${localItem.code}`}
                      value={replacementModule}
                      onChange={(event) =>
                        setReplacementModule(event.target.value)
                      }
                      className={selectClassName}
                    >
                      <option value="" className={optionClassName}>
                        {specializationQuery.isLoading ||
                        supplementaryQuery.isLoading
                          ? dict.planner.dashboard?.replacementLoading ??
                            "Loading modules..."
                          : dict.planner.dashboard?.replacementSelectPlaceholder ??
                            "Select module"}
                      </option>
                      {replacementModules.map((mod) => (
                        <option
                          key={`${mod.kind}-${mod.code}`}
                          value={mod.code}
                          className={optionClassName}
                        >
                          {mod.name_en || mod.name_de || mod.code}
                          {mod.kind === "custom"
                            ? ` (${dict.planner.dashboard?.customModules ?? "Custom"})`
                            : ""}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 text-xs text-white/70">
                  <Badge className="bg-white/10 text-white/80 border border-white/15">
                    {dict.planner.dashboard?.replacementTransferLabel ??
                      "Transfer attempts"}
                    : {transferExamState ? "Yes" : "No"}
                  </Badge>
                  {requiresApproval ? (
                    <Badge className="bg-amber-400/10 text-amber-100 border border-amber-300/30">
                      {dict.planner.dashboard?.replacementApprovalLabel ??
                        "Requires approval"}
                    </Badge>
                  ) : null}
                  {irreversible ? (
                    <Badge className="bg-amber-400/20 text-amber-100 border border-amber-300/40">
                      {dict.planner.dashboard?.replacementIrreversibleLabel ??
                        "Irreversible"}
                    </Badge>
                  ) : null}
                </div>
                {irreversible ? (
                  <label className="flex items-center gap-2 text-xs text-white/70">
                    <input
                      type="checkbox"
                      checked={confirmIrreversible}
                      onChange={(event) =>
                        setConfirmIrreversible(event.target.checked)
                      }
                      className="h-4 w-4 rounded border border-white/20 bg-transparent"
                    />
                    {dict.planner.dashboard?.replacementIrreversibleConfirm ??
                      "I understand this replacement cannot be reversed."}
                  </label>
                ) : null}
                {replacementError ? (
                  <div className="text-xs text-rose-300">{replacementError}</div>
                ) : null}
                {replacementViolations.length > 0 ? (
                  <div className="rounded-lg border border-rose-400/30 bg-rose-500/10 p-3 text-xs text-rose-100 space-y-3">
                    {(() => {
                      const groups = replacementViolations.reduce<
                        Record<string, string[]>
                      >((acc, violation) => {
                        const key = violation.severity || "error";
                        acc[key] = acc[key] || [];
                        acc[key].push(violation.message);
                        return acc;
                      }, {});
                      const order = ["error", "warning", "info"];
                      return order
                        .filter((key) => groups[key]?.length)
                        .map((key) => (
                          <div key={key}>
                            <div className="text-[11px] uppercase tracking-[0.2em] text-rose-100/80">
                              {key}
                            </div>
                            <div className="mt-1 space-y-1">
                              {groups[key].map((message, index) => (
                                <div
                                  key={`${key}-${index}`}
                                  dangerouslySetInnerHTML={{ __html: message }}
                                />
                              ))}
                            </div>
                          </div>
                        ));
                    })()}
                  </div>
                ) : null}
                <div className="flex justify-end">
                  <Button
                    type="button"
                    onClick={onApplyReplacement}
                    disabled={
                      applyReplacementMutation.isPending ||
                      specializationQuery.isLoading ||
                      supplementaryQuery.isLoading ||
                      (irreversible && !confirmIrreversible)
                    }
                    className="hover:bg-teal-300 hover:text-black"
                  >
                    {dict.planner.dashboard?.replacementAction ??
                      "Apply replacement"}
                  </Button>
                </div>
              </div>
            ) : null}

            <div className="mt-8 flex flex-wrap justify-end gap-2 border-t border-white/10 pt-4">
              <Button
                variant="ghost"
                onClick={closeDialog}
                className="text-white/70 hover:text-black hover:bg-teal-300"
              >
                {dict.planner.dashboard.cancel}
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={onResetAttempts}
                disabled={resetAttemptsMutation.isPending}
                className="text-rose-200/80 hover:text-rose-100"
              >
                {dict.planner.dashboard.resetAttempts ?? "Reset attempts"}
              </Button>
              <Button
                onClick={onSaveAll}
                disabled={
                  updatePlanMutation.isPending ||
                  createAttemptMutation.isPending
                }
                className="hover:bg-teal-300 hover:text-black"
              >
                {dict.planner.dashboard.savePlan}
              </Button>
            </div>
            </GlowCardContent>
            </GlowCard>
          </div>
        </div>
      ) : null}
    </>
  );
}
