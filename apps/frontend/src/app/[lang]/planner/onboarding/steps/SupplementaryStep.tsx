"use client";

import * as React from "react";
import { Header } from "@/components/ui/header";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { LoadingCard } from "@/components/ui/cards/loading";

import { useStudentMe } from "@/lib/queries/student/profile";
import { useRuleset } from "@/lib/queries/catalog/ruleset";
import { useSupplementaryOptions } from "@/lib/queries/catalog/supplementary";
import {
  useCreateSupplementaryCustomModule,
  useClearSupplementaryModules,
  useDeleteCustomModule,
  usePickSupplementaryCustomModules,
  useSaveSupplementaryModules,
  useUpdateSupplementaryCustomModule,
  useUpdatePlanItem,
} from "@/lib/queries/student/supplementary";
import { useValidateMe } from "@/lib/queries/student/ruleset";
import { pickLang } from "@/app/i18n/utils";
import type { LanguageProps } from "@/app/i18n/types";

function collectMetricCodesFromExpr(expr: unknown): Set<string> {
  const out = new Set<string>();

  const walk = (v: unknown) => {
    if (!v) return;
    if (Array.isArray(v)) {
      for (const x of v) walk(x);
      return;
    }
    if (typeof v === "object") {
      const obj = v as Record<string, unknown>;
      if (typeof obj.var === "string") {
        const s = obj.var;
        if (s.startsWith("metrics.")) out.add(s.slice("metrics.".length));
      }
      for (const k of Object.keys(obj)) walk(obj[k]);
    }
  };

  walk(expr);
  return out;
}

function collectMetricThresholdsFromExpr(
  expr: unknown,
  metricCodes: Set<string>
): number[] {
  const out: number[] = [];
  const ops = new Set([">=", "<=", "==", ">", "<"]);

  const getMetricCode = (value: unknown) => {
    if (!value || typeof value !== "object") return null;
    const v = (value as Record<string, unknown>).var;
    if (typeof v !== "string" || !v.startsWith("metrics.")) return null;
    const code = v.slice("metrics.".length);
    return metricCodes.has(code) ? code : null;
  };

  const walk = (node: unknown) => {
    if (!node) return;
    if (Array.isArray(node)) {
      for (const v of node) walk(v);
      return;
    }
    if (typeof node !== "object") return;

    const obj = node as Record<string, unknown>;
    for (const key of Object.keys(obj)) {
      const value = obj[key];
      if (ops.has(key) && Array.isArray(value) && value.length === 2) {
        const [left, right] = value as unknown[];
        const leftMetric = getMetricCode(left);
        const rightMetric = getMetricCode(right);
        if (leftMetric && typeof right === "number") out.push(right);
        if (rightMetric && typeof left === "number") out.push(left);
      }
      walk(value);
    }
  };

  walk(expr);
  return out;
}

function formatLpEffort(lp?: number | null, workload?: string | null) {
  const lpText = typeof lp === "number" ? `${lp.toFixed(1)} LP` : "-";
  const wl = (workload ?? "").trim();
  return wl ? `${lpText} (${wl})` : lpText;
}

export function SupplementaryStep({ lang, dict }: LanguageProps) {
  const { data: me } = useStudentMe();
  const poCode = me?.profile?.po_code ?? "";
  const specCode = me?.profile?.specialization_code ?? "";

  const {
    data: options,
    isLoading,
    error,
  } = useSupplementaryOptions(poCode, specCode);

  const saveMutation = useSaveSupplementaryModules();
  const clearSupplementaryMutation = useClearSupplementaryModules();
  const createCustomMutation = useCreateSupplementaryCustomModule();
  const pickCustomMutation = usePickSupplementaryCustomModules();
  const updateCustomMutation = useUpdateSupplementaryCustomModule();
  const deleteCustomMutation = useDeleteCustomModule();
  const updatePlanItemMutation = useUpdatePlanItem();
  const validateMutation = useValidateMe();
  const rulesetMutation = useRuleset();
  const fetchRulesetRef = React.useRef(rulesetMutation.mutateAsync);

  React.useEffect(() => {
    fetchRulesetRef.current = rulesetMutation.mutateAsync;
  }, [rulesetMutation.mutateAsync]);

  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const selectionInitialized = React.useRef(false);

  const [rulesLoading, setRulesLoading] = React.useState(false);
  const [rulesError, setRulesError] = React.useState<string | null>(null);
  const [suppRulesHtml, setSuppRulesHtml] = React.useState<string[]>([]);
  const [requiredLp, setRequiredLp] = React.useState<number | null>(null);

  const [customForm, setCustomForm] = React.useState({
    code: "",
    title: "",
    creditPoints: "",
    semester: "1",
    moduleType: "SONSTIGES",
    offeredIn: "WS/SS",
  });
  const [customError, setCustomError] = React.useState<string | null>(null);
  const [isModalOpen, setIsModalOpen] = React.useState(false);
  const [modalLines, setModalLines] = React.useState<string[]>([]);
  const [modalHtml, setModalHtml] = React.useState<string | null>(null);
  const [isCompleting, setIsCompleting] = React.useState(false);
  const [editingCode, setEditingCode] = React.useState<string | null>(null);
  const [editForm, setEditForm] = React.useState({
    title: "",
    creditPoints: "",
    moduleType: "SONSTIGES",
    semester: "1",
    offeredIn: "WS/SS",
  });
  const [combinedFilter, setCombinedFilter] = React.useState<string>("all");
  const [searchTerm, setSearchTerm] = React.useState<string>("");
  const [visibleCount, setVisibleCount] = React.useState<number>(12);

  const moduleTypeOptions = React.useMemo(
    () => [
      "VORLESUNG",
      "PROJEKT",
      "SEMINAR",
      "THESIS",
      "PRAKTIKUM",
      "SONSTIGES",
    ],
    []
  );
  const offeredInOptions = React.useMemo(() => ["WS", "SS", "WS/SS"], []);

  const modules = React.useMemo(() => options?.modules ?? [], [options?.modules]);
  const buckets = React.useMemo(() => options?.buckets ?? [], [options?.buckets]);
  const specializations = React.useMemo(
    () => options?.specializations ?? [],
    [options?.specializations]
  );

  React.useEffect(() => {
    if (selectionInitialized.current) return;
    if (!options || !me?.plan) return;

    const bucketKey = options.supplementary_bucket_key;
    if (!bucketKey) {
      selectionInitialized.current = true;
      return;
    }

    const allowedCodes = new Set(modules.map((m) => m.code));
    const preselected: string[] = [];

    for (const item of me.plan.items ?? []) {
      if (item.ref.kind !== "catalog") continue;
      const entry = me.plan.catalog?.[item.ref.code];
      if (entry?.bucket === bucketKey && allowedCodes.has(item.ref.code)) {
        preselected.push(item.ref.code);
      }
    }

    setSelected(new Set(preselected));
    selectionInitialized.current = true;
  }, [modules, me?.plan, options]);

  React.useEffect(() => {
    if (!poCode) return;

    let alive = true;

    async function loadRules() {
      try {
        setRulesLoading(true);
        setRulesError(null);

        const ruleset = await fetchRulesetRef.current(poCode);
        const suppMetricCodes = new Set(
          (ruleset.metrics ?? [])
            .filter((m) => m.bucket_purpose === "SUPP_SELECTION")
            .map((m) => m.code)
        );

        const relevantConstraints = (ruleset.constraints ?? []).filter((c) => {
          const used = collectMetricCodesFromExpr(c.expr_jsonb);
          for (const metricCode of used) {
            if (suppMetricCodes.has(metricCode)) return true;
          }
          return false;
        });

        const htmls = relevantConstraints
          .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))
          .map(
            (c) =>
              (lang === "de"
                ? c.message_template_de
                : c.message_template_en) ?? ""
          )
          .map((s) => s.trim())
          .filter(Boolean);

        const totalRequired = ruleset.required_total_credit_points;
        if (totalRequired) {
          const totalMsg =
            lang === "de"
              ? `<div><strong>Gesamt</strong>: Mindestens <em>${totalRequired} LP</em> erforderlich.</div>`
              : `<div><strong>Total</strong>: At least <em>${totalRequired} CP</em> required.</div>`;
          htmls.unshift(totalMsg);
        }

        const thresholds: number[] = [];
        for (const c of relevantConstraints) {
          thresholds.push(
            ...collectMetricThresholdsFromExpr(c.expr_jsonb, suppMetricCodes)
          );
        }

        const target = thresholds.length ? Math.max(...thresholds) : null;

        if (alive) {
          setSuppRulesHtml(htmls);
          setRequiredLp(target);
        }
      } catch (e) {
        if (alive)
          setRulesError(
            e instanceof Error ? e.message : "ruleset_fetch_failed"
          );
      } finally {
        if (alive) setRulesLoading(false);
      }
    }

    loadRules();
    return () => {
      alive = false;
    };
  }, [lang, poCode]);

  React.useEffect(() => {
    setVisibleCount(12);
  }, [combinedFilter, searchTerm, modules.length]);

  const filteredModules = React.useMemo(() => {
    const term = searchTerm.trim().toLowerCase();
    return modules.filter((m) => {
      if (combinedFilter !== "all") {
        if (combinedFilter.startsWith("bucket:")) {
          const key = combinedFilter.slice("bucket:".length);
          if (m.bucket_key !== key) return false;
        } else if (combinedFilter.startsWith("spec:")) {
          const key = combinedFilter.slice("spec:".length);
          if (!m.specialization_keys.includes(key)) return false;
        }
      }
      if (!term) return true;
      const title =
        pickLang(lang, m.name_de, m.name_en)?.toLowerCase() ?? "";
      return (
        m.code.toLowerCase().includes(term) ||
        title.includes(term)
      );
    });
  }, [combinedFilter, lang, modules, searchTerm]);

  const visibleModules = React.useMemo(() => {
    return filteredModules.slice(0, visibleCount);
  }, [filteredModules, visibleCount]);

  const selectedModules = React.useMemo(() => {
    const arr = modules.filter((m) => selected.has(m.code));
    arr.sort((a, b) =>
      pickLang(lang, a.name_de, a.name_en).localeCompare(
        pickLang(lang, b.name_de, b.name_en)
      )
    );
    return arr;
  }, [lang, modules, selected]);

  const selectedCustomModules = React.useMemo(() => {
    const items = me?.plan?.items ?? [];
    const customMap = me?.plan?.custom ?? {};
    const out: Array<
      (typeof customMap)[string] & { semester?: number }
    > = [];
    const seen = new Set<string>();

    for (const item of items) {
      if (item.ref.kind !== "custom") continue;
      if (seen.has(item.ref.code)) continue;
      const cm = customMap[item.ref.code];
      if (!cm || (cm.bucket_hint ?? "").trim() !== "SUPP_SELECTION") continue;
      seen.add(item.ref.code);
      out.push({ ...cm, semester: item.semester });
    }

    return out;
  }, [me?.plan?.custom, me?.plan?.items]);

  const selectedLp = React.useMemo(() => {
    const catalogLp = selectedModules.reduce(
      (sum, m) => sum + (m.credit_points ?? 0),
      0
    );
    const customLp = selectedCustomModules.reduce(
      (sum, m) => sum + (m.credit_points ?? 0),
      0
    );
    return catalogLp + customLp;
  }, [selectedCustomModules, selectedModules]);
  const totalPlannedLp = React.useMemo(() => {
    const items = me?.plan?.items ?? [];
    const catalog = me?.plan?.catalog ?? {};
    const custom = me?.plan?.custom ?? {};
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
    for (const code of selected) {
      const key = `catalog:${code}`;
      if (seen.has(key)) continue;
      seen.add(key);
      const mod = modules.find((m) => m.code === code);
      sum += mod?.credit_points ?? 0;
    }
    return sum;
  }, [me?.plan?.catalog, me?.plan?.custom, me?.plan?.items, modules, selected]);
  const requiredTotalLp = me?.profile?.required_total_credit_points ?? null;

  const progressPct = React.useMemo(() => {
    if (requiredLp && requiredLp > 0) {
      return Math.min(100, (selectedLp / requiredLp) * 100);
    }
    return Math.min(100, selectedLp * 4);
  }, [requiredLp, selectedLp]);

  const toggle = (code: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });
  };

  const onContinue = async () => {
    if (!selected.size) return;
    setIsModalOpen(true);
    setModalHtml(null);
    setModalLines([
      dict.planner?.onboarding?.supplementary?.validating ?? "Validating…",
    ]);
    try {
      setModalLines((xs) => [
        ...xs,
        dict.planner?.onboarding?.supplementary?.saving ??
          "Saving selection…",
      ]);
      await saveMutation.mutateAsync(Array.from(selected));

      setModalLines((xs) => [
        ...xs,
        dict.planner?.onboarding?.supplementary?.runningRules ??
          "Running rule checks…",
      ]);
      const result = await validateMutation.mutateAsync({
        enforceTotalCp: true,
      });
      const ruleset = await fetchRulesetRef.current(poCode);

      const suppMetricCodes = new Set(
        (ruleset.metrics ?? [])
          .filter((m) => m.bucket_purpose === "SUPP_SELECTION")
          .map((m) => m.code)
      );

      const suppConstraintKeys = new Set<string>();
      for (const c of ruleset.constraints ?? []) {
        const used = collectMetricCodesFromExpr(c.expr_jsonb);
        for (const metricCode of used) {
          if (suppMetricCodes.has(metricCode)) {
            suppConstraintKeys.add(c.key);
            break;
          }
        }
      }
      const allViolations = result.violations ?? [];
      const totalViolation = allViolations.find(
        (v) => v.key === "min.total.credit_points"
      );
      const suppViolations = allViolations.filter((v) =>
        suppConstraintKeys.has(v.key)
      );

      const firstViolation =
        suppViolations[0] ?? totalViolation ?? null;

      if (firstViolation) {
        const html =
          lang === "de"
            ? firstViolation.message_de
            : firstViolation.message_en;
        setModalLines((xs) => [
          ...xs,
          dict.planner?.onboarding?.supplementary?.fixTitle ??
            "Please adjust your supplementary modules:",
        ]);
        setModalHtml(html || "Validation failed.");
        return;
      }

      setModalLines((xs) => [
        ...xs,
        dict.planner?.onboarding?.supplementary?.ok ?? "Looks good ",
      ]);
      setIsCompleting(true);
      await new Promise((resolve) => setTimeout(resolve, 900));
      setIsCompleting(false);
      setIsModalOpen(false);
    } catch (e) {
      setModalHtml(
        e instanceof Error ? e.message : "Validation failed."
      );
    }
  };

  const targetSemesters = me?.profile?.target_semesters ?? null;
  const clampSemester = React.useCallback(
    (value: number) => {
      if (!Number.isFinite(value) || value <= 0) return 1;
      if (targetSemesters && value > targetSemesters) return targetSemesters;
      return value;
    },
    [targetSemesters]
  );

  function normalizeOfferedIn(value: string | null | undefined): "WS" | "SS" | "WS/SS" {
    if (value === "WS" || value === "SS" || value === "WS/SS") return value;
    return "WS/SS";
  }

  const onCreateCustom = async (event: React.FormEvent) => {
    event.preventDefault();
    setCustomError(null);

    const code = customForm.code.trim();
    const title = customForm.title.trim();
    const creditPoints = Number(customForm.creditPoints);
    const semester = clampSemester(Number(customForm.semester));
    const moduleType = customForm.moduleType.trim();
    const offeredIn = customForm.offeredIn.trim();

    if (
      !code ||
      !title ||
      !Number.isFinite(creditPoints) ||
      creditPoints <= 0 ||
      !offeredIn
    ) {
      setCustomError(
        dict.planner?.onboarding?.supplementary?.customInvalid ??
          "Please fill out all custom module fields."
      );
      return;
    }

    try {
      await createCustomMutation.mutateAsync({
        code,
        title,
        credit_points: creditPoints,
        bucket_hint: "SUPP_SELECTION",
        module_type: moduleType,
        offered_in: normalizeOfferedIn(offeredIn),
      });
      await pickCustomMutation.mutateAsync({
        custom_codes: [code],
        semester,
      });
      setCustomForm({
        code: "",
        title: "",
        creditPoints: "",
        semester: "1",
        moduleType: "SONSTIGES",
        offeredIn: "WS/SS",
      });
    } catch (e) {
      setCustomError(e instanceof Error ? e.message : "custom_module_failed");
    }
  };

  const onEditCustom = (code: string) => {
    const cm = selectedCustomModules.find((m) => m.code === code);
    if (!cm) return;
    setEditingCode(code);
    setEditForm({
      title: cm.title ?? "",
      creditPoints: String(cm.credit_points ?? ""),
      moduleType: cm.module_type || "SONSTIGES",
      semester: String(cm.semester ?? 1),
      offeredIn: cm.offered_in || "WS/SS",
    });
  };

  const onUpdateCustom = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!editingCode) return;
    const title = editForm.title.trim();
    const creditPoints = Number(editForm.creditPoints);
    const moduleType = editForm.moduleType.trim();
    const semester = clampSemester(Number(editForm.semester));
    const offeredIn = editForm.offeredIn.trim();
    if (
      !title ||
      !Number.isFinite(creditPoints) ||
      creditPoints <= 0 ||
      !offeredIn
    ) {
      setCustomError(
        dict.planner?.onboarding?.supplementary?.customInvalid ??
          "Please fill out all custom module fields."
      );
      return;
    }

    await updateCustomMutation.mutateAsync({
      code: editingCode,
      payload: {
        title,
        credit_points: creditPoints,
        module_type: moduleType,
        offered_in: normalizeOfferedIn(offeredIn),
      },
    });
    await updatePlanItemMutation.mutateAsync({
      kind: "custom",
      code: editingCode,
      payload: { semester },
    });
    setEditingCode(null);
  };

  const onDeleteCustom = async (code: string) => {
    const msg =
      dict.planner?.onboarding?.supplementary?.customDeleteConfirm ??
      "Delete this custom module?";
    if (!window.confirm(msg)) return;
    await deleteCustomMutation.mutateAsync(code);
    if (editingCode === code) setEditingCode(null);
  };

  const canCreateCustom =
    customForm.code.trim().length > 0 &&
    customForm.title.trim().length > 0 &&
    Number(customForm.creditPoints) > 0 &&
    customForm.moduleType.trim().length > 0 &&
    customForm.offeredIn.trim().length > 0 &&
    Number(customForm.semester) > 0;

  return (
    <GlowCard maxWidth="7xl">
      <GlowCardContent className="p-8 md:p-10 space-y-8">
        <Header
          title={
            dict.planner?.onboarding?.supplementary?.title ??
            "Choose supplementary modules"
          }
          subtitle={
            dict.planner?.onboarding?.supplementary?.subtitle ??
            "Pick additional modules outside your specialization."
          }
        />

        <Separator className="bg-white/10" />

        {isLoading ? (
          <LoadingCard
            loadingText={
              dict.planner?.onboarding?.supplementary?.loading ??
              "Loading supplementary modules…"
            }
            contentHeight="30vh"
          />
        ) : error ? (
          <div className="text-sm text-red-400">
            {(error as Error)?.message ??
              dict.planner?.onboarding?.supplementary?.loadError ??
              "Unable to load supplementary modules."}
          </div>
        ) : (
          <>
            <div className="space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <div className="text-slate-200/80">
                    {dict.planner?.onboarding?.supplementary?.lpLabel ??
                      "Selected CP"}
                    :{" "}
                    <span className="font-semibold text-white tabular-nums">
                      {selectedLp}
                    </span>
                    {requiredLp ? (
                      <span className="text-white/60"> / {requiredLp}</span>
                    ) : null}
                  </div>

                <div className="text-xs text-white/50">
                  {dict.planner?.onboarding?.supplementary?.progressHint ??
                    "Stay within the required CP range."}
                </div>
              </div>

              <div className="text-xs text-white/60">
                {(dict.planner?.onboarding?.supplementary?.planTotalLabel ??
                  "Planned total")}{" "}
                <span className="font-semibold text-white tabular-nums">
                  {totalPlannedLp}
                </span>
                {requiredTotalLp ? (
                  <span className="text-white/60"> / {requiredTotalLp}</span>
                ) : null}
              </div>

              <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                <div
                  className="h-2 rounded-full bg-gradient-to-r from-teal-400/60 via-cyan-300/40 to-violet-400/50"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            <div className="rounded-2xl border border-white/10 bg-black/30 p-6 md:p-7 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
              <div className="text-sm font-semibold text-white/90 mb-3">
                {dict.planner?.onboarding?.supplementary?.rulesTitle ??
                  "Rules for supplementary selection"}
              </div>

              {rulesLoading && (
                <div className="text-sm text-slate-300/80">
                  {dict.planner?.onboarding?.supplementary?.rulesLoading ??
                    "Loading rules…"}
                </div>
              )}

              {rulesError && (
                <div className="text-sm text-red-300/90">
                  {(dict.planner?.onboarding?.supplementary?.rulesError ??
                    "Could not load rules:") +
                    " " +
                    rulesError}
                </div>
              )}

              {!rulesLoading && !rulesError && suppRulesHtml.length === 0 && (
                <div className="text-sm text-slate-300/80">
                  {dict.planner?.onboarding?.supplementary?.rulesEmpty ??
                    "No supplementary rules defined."}
                </div>
              )}

              <div className="space-y-2">
                {suppRulesHtml.map((html, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-white/10 bg-white/[0.03] p-3 text-sm text-slate-100/90"
                    dangerouslySetInnerHTML={{ __html: html }}
                  />
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 gap-5">
              <div className="rounded-2xl border border-white/10 bg-black/30 p-5 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
                <div className="text-sm font-semibold text-white/90 mb-3">
                  {dict.planner?.onboarding?.supplementary?.detailsTitle ??
                    "Selected modules"}
                </div>

                <div className="rounded-2xl border border-white/10 bg-white/[0.02] overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="min-w-[760px] w-full text-sm">
                      <thead className="bg-white/[0.04] text-white/70">
                        <tr className="text-[12px] uppercase tracking-wide">
                          <th className="text-left py-3 px-4 w-[14%] border-b border-white/10">
                            {dict.planner?.onboarding?.supplementary?.colSwsType ??
                              "SWS/Type"}
                          </th>
                          <th className="text-left py-3 px-4 w-[18%] border-b border-white/10">
                            {dict.planner?.onboarding?.supplementary?.colModuleNo ??
                              "Module Number"}
                          </th>
                          <th className="text-left py-3 px-4 border-b border-white/10">
                            {dict.planner?.onboarding?.supplementary?.colTitle ??
                              "Title"}
                          </th>
                          <th className="text-left py-3 px-4 w-[22%] border-b border-white/10">
                            {dict.planner?.onboarding?.supplementary?.colOfferedIn ??
                              "Semester orientation, Location"}
                          </th>
                          <th className="text-right py-3 px-4 w-[16%] border-b border-white/10">
                            {dict.planner?.onboarding?.supplementary?.colLpEffort ??
                              "LP (Effort)"}
                          </th>
                          <th className="text-right py-3 px-4 w-[10%] border-b border-white/10">
                            {dict.planner?.onboarding?.supplementary?.colActions ??
                              "Actions"}
                          </th>
                        </tr>
                      </thead>

                      <tbody>
                        {selectedModules.length === 0 ? (
                          <tr>
                            <td className="py-10 px-4 text-white/55" colSpan={6}>
                              {dict.planner?.onboarding?.supplementary?.emptySelection ??
                                "Select modules on the left to see them here."}
                            </td>
                          </tr>
                        ) : (
                          selectedModules.map((m) => {
                            const swsType = (m.workload ?? "").trim()
                              ? m.workload
                              : "—";
                            const offered = (m.offered_in ?? "").trim()
                              ? m.offered_in
                              : "—";

                            return (
                              <tr
                                key={m.code}
                                className="hover:bg-white/[0.02] transition-colors"
                              >
                                <td className="py-3 px-4 text-white/70 border-b border-white/5">
                                  {swsType}
                                </td>
                                <td className="py-3 px-4 font-mono text-white/90 border-b border-white/5">
                                  {m.code}
                                </td>
                                <td className="py-3 px-4 border-b border-white/5">
                                  <div className="text-white/90">
                                    {pickLang(lang, m.name_de, m.name_en) ||
                                      m.code}
                                  </div>

                                  {m.url ? (
                                    <a
                                      href={m.url}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="text-xs text-teal-300/90 hover:text-teal-200 underline underline-offset-2"
                                    >
                                      {dict.planner?.onboarding?.supplementary
                                        ?.moduleLink ?? "Module page"}
                                    </a>
                                  ) : null}
                                </td>
                                <td className="py-3 px-4 text-white/70 border-b border-white/5">
                                  {offered}
                                </td>
                                <td className="py-3 px-4 text-right text-white/90 tabular-nums border-b border-white/5">
                                  {formatLpEffort(m.credit_points, m.workload)}
                                </td>
                                <td className="py-3 px-4 text-right border-b border-white/5">
                                  <Button
                                    variant="ghost"
                                    onClick={() => toggle(m.code)}
                                    className="text-slate-200/80 hover:text-black hover:bg-teal-300"
                                  >
                                    {dict.planner?.onboarding?.supplementary
                                      ?.remove ?? "Remove"}
                                  </Button>
                                </td>
                              </tr>
                            );
                          })
                        )}
                      </tbody>
                    </table>
                  </div>

                  <div className="flex justify-end">
                    <div className="w-[240px] border-t border-l border-white/10 bg-white/[0.03]">
                      <div className="flex items-center justify-between px-4 py-3 text-sm">
                        <div className="text-white/70">
                          {dict.planner?.onboarding?.supplementary?.total ??
                            "Total LP"}
                          :
                        </div>
                        <div className="font-semibold text-white tabular-nums">
                          {selectedLp}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="mt-5">
                  <div className="text-sm font-semibold text-white/90 mb-2">
                    {dict.planner?.onboarding?.supplementary?.customTitle ??
                      "Custom supplementary modules"}
                  </div>
                  {selectedCustomModules.length === 0 ? (
                    <div className="text-xs text-white/50">
                      {dict.planner?.onboarding?.supplementary?.customEmpty ??
                        "No custom supplementary modules yet."}
                    </div>
                  ) : (
                    <div className="space-y-2">
                  {selectedCustomModules.map((cm) => (
                        <div
                          key={cm.code}
                          className="rounded-xl border border-white/10 bg-white/[0.03] px-3 py-2 text-sm"
                        >
                          <div className="flex items-start justify-between gap-3">
                            <div>
                              <div className="text-white/90 font-medium">
                                {cm.title}
                              </div>
                              <div className="text-xs text-white/50 font-mono">
                                {cm.code}
                              </div>
                              <div className="text-xs text-white/50 mt-1">
                                {dict.planner?.onboarding?.supplementary
                                  ?.customTypeLabel ?? "Type"}:{" "}
                                <span className="text-white/80">
                                  {cm.module_type || "SONSTIGES"}
                                </span>
                              </div>
                              <div className="text-xs text-white/50 mt-1">
                                {dict.planner?.onboarding?.supplementary
                                  ?.customOfferedIn ?? "Offered in"}
                                :{" "}
                                <span className="text-white/80">
                                  {cm.offered_in || "WS/SS"}
                                </span>
                              </div>
                              <div className="text-xs text-white/50 mt-1">
                                {dict.planner?.onboarding?.supplementary
                                  ?.customSemester ?? "Semester"}
                                :{" "}
                                <span className="text-white/80">
                                  {cm.semester ?? 1}
                                </span>
                              </div>
                            </div>
                            <div className="text-white/80 tabular-nums">
                              {cm.credit_points} LP
                            </div>
                          </div>

                          <div className="mt-3 flex gap-2">
                            <Button
                              type="button"
                              variant="ghost"
                              onClick={() => onEditCustom(cm.code)}
                              className="text-slate-200/80 hover:text-slate-100"
                            >
                              {dict.planner?.onboarding?.supplementary
                                ?.customEdit ?? "Edit"}
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              onClick={() => onDeleteCustom(cm.code)}
                              className="text-red-300/80 hover:text-red-200"
                            >
                              {dict.planner?.onboarding?.supplementary
                                ?.customDelete ?? "Delete"}
                            </Button>
                          </div>

                          {editingCode === cm.code ? (
                            <form
                              className="mt-3 space-y-3"
                              onSubmit={onUpdateCustom}
                            >
                              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                <div className="space-y-1">
                                  <Label className="text-white/70 text-xs">
                                    {dict.planner?.onboarding?.supplementary
                                      ?.customTitleLabel ?? "Title"}
                                  </Label>
                                  <Input
                                    value={editForm.title}
                                    onChange={(e) =>
                                      setEditForm((prev) => ({
                                        ...prev,
                                        title: e.target.value,
                                      }))
                                    }
                                    className="bg-white/5 border-white/10 text-white"
                                  />
                                </div>
                                <div className="space-y-1">
                                  <Label className="text-white/70 text-xs">
                                    {dict.planner?.onboarding?.supplementary
                                      ?.customCreditPoints ??
                                      "Credit points"}
                                  </Label>
                                  <Input
                                    type="number"
                                    min={1}
                                    value={editForm.creditPoints}
                                    onChange={(e) =>
                                      setEditForm((prev) => ({
                                        ...prev,
                                        creditPoints: e.target.value,
                                      }))
                                    }
                                    className="bg-white/5 border-white/10 text-white"
                                  />
                                </div>
                              </div>
                              <div className="space-y-1">
                                <Label className="text-white/70 text-xs">
                                  {dict.planner?.onboarding?.supplementary
                                    ?.customSemester ?? "Semester"}
                                </Label>
                                <Input
                                  type="number"
                                  min={1}
                                  max={targetSemesters ?? undefined}
                                  value={editForm.semester}
                                  onChange={(e) =>
                                    setEditForm((prev) => ({
                                      ...prev,
                                      semester: e.target.value,
                                    }))
                                  }
                                  className="bg-white/5 border-white/10 text-white"
                                />
                              </div>
                              <div className="space-y-1">
                                <Label className="text-white/70 text-xs">
                                  {dict.planner?.onboarding?.supplementary
                                    ?.customTypeLabel ?? "Type"}
                                </Label>
                                <select
                                  value={editForm.moduleType}
                                  onChange={(e) =>
                                    setEditForm((prev) => ({
                                      ...prev,
                                      moduleType: e.target.value,
                                    }))
                                  }
                                  className="h-9 w-full rounded-md border border-white/10 bg-white/5 px-3 text-sm text-white/90 focus:outline-none focus:ring-2 focus:ring-teal-400/30"
                                >
                                  {moduleTypeOptions.map((type) => (
                                    <option
                                      key={type}
                                      value={type}
                                      className="bg-[#0b1220] text-white"
                                    >
                                      {type}
                                    </option>
                                  ))}
                                </select>
                              </div>
                              <div className="space-y-1">
                                <Label className="text-white/70 text-xs">
                                  {dict.planner?.onboarding?.supplementary
                                    ?.customOfferedIn ?? "Offered in"}
                                </Label>
                                <select
                                  value={editForm.offeredIn}
                                  onChange={(e) =>
                                    setEditForm((prev) => ({
                                      ...prev,
                                      offeredIn: e.target.value,
                                    }))
                                  }
                                  className="h-9 w-full rounded-md border border-white/10 bg-white/5 px-3 text-sm text-white/90 focus:outline-none focus:ring-2 focus:ring-teal-400/30"
                                >
                                  {offeredInOptions.map((value) => (
                                    <option
                                      key={value}
                                      value={value}
                                      className="bg-[#0b1220] text-white"
                                    >
                                      {value}
                                    </option>
                                  ))}
                                </select>
                              </div>
                              <div className="flex gap-2">
                                <Button
                                  type="submit"
                                  disabled={updateCustomMutation.isPending}
                                  className="bg-white/10 hover:bg-white/15 text-teal-50 border border-white/10"
                                >
                                  {updateCustomMutation.isPending
                                    ? dict.planner?.saving ?? "Saving…"
                                    : dict.planner?.onboarding?.supplementary
                                        ?.customSave ?? "Save"}
                                </Button>
                                <Button
                                  type="button"
                                  variant="ghost"
                                  onClick={() => setEditingCode(null)}
                                  className="text-slate-200/80 hover:text-slate-100"
                                >
                                  {dict.planner?.onboarding?.supplementary
                                    ?.customCancel ?? "Cancel"}
                                </Button>
                              </div>
                            </form>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="rounded-2xl border border-white/10 bg-black/30 p-5 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
                <div className="text-sm font-semibold text-white/90 mb-3">
                  {dict.planner?.onboarding?.supplementary?.listTitle ??
                    "Available modules"}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-[1fr_220px] gap-3 mb-4">
                  <div className="space-y-2">
                    <Label className="text-white/70 text-xs">
                      {dict.planner?.onboarding?.supplementary?.searchLabel ??
                        "Search"}
                    </Label>
                    <Input
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      placeholder={
                        dict.planner?.onboarding?.supplementary
                          ?.searchPlaceholder ?? "Search by code or title"
                      }
                      className="bg-white/5 border-white/10 text-white"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label className="text-white/70 text-xs">
                      {dict.planner?.onboarding?.supplementary?.filterLabel ??
                        "Filter"}
                    </Label>
                    <select
                      value={combinedFilter}
                      onChange={(e) => setCombinedFilter(e.target.value)}
                      className="h-9 w-full rounded-md border border-white/10 bg-white/5 px-3 text-sm text-white/90 focus:outline-none focus:ring-2 focus:ring-teal-400/30"
                    >
                      <option value="all" className="bg-[#0b1220] text-white">
                        {dict.planner?.onboarding?.supplementary?.filterAll ??
                          "All modules"}
                      </option>
                      {buckets.map((b) => (
                        <option
                          key={`bucket:${b.key}`}
                          value={`bucket:${b.key}`}
                          className="bg-[#0b1220] text-white"
                        >
                          {(dict.planner?.onboarding?.supplementary
                            ?.bucketPrefix ??
                            "Bucket:") +
                            " " +
                            (pickLang(lang, b.name_de, b.name_en) || b.key)}
                        </option>
                      ))}
                      {specializations.map((s) => (
                        <option
                          key={`spec:${s.key}`}
                          value={`spec:${s.key}`}
                          className="bg-[#0b1220] text-white"
                        >
                          {(dict.planner?.onboarding?.supplementary
                            ?.specPrefix ??
                            "Spec:") +
                            " " +
                            (pickLang(lang, s.name_de, s.name_en) || s.key)}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="space-y-2">
                  {visibleModules.map((m) => {
                    const title = pickLang(lang, m.name_de, m.name_en) || m.code;
                    const checked = selected.has(m.code);

                    return (
                      <label
                        key={m.code}
                        className={[
                          "flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition",
                          checked
                            ? "border-teal-400/30 bg-teal-500/10"
                            : "border-white/10 hover:bg-white/[0.03] hover:border-white/20",
                        ].join(" ")}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggle(m.code)}
                          className="h-4 w-4 rounded border border-white/25 bg-white/10 accent-teal-400"
                        />

                        <div className="flex-1 min-w-0">
                          <div className="font-medium text-white/90 truncate">
                            {title}
                          </div>
                          <div className="text-xs text-white/50 font-mono">
                            {m.code}
                          </div>
                        </div>

                        <div className="text-sm text-white/80 tabular-nums">
                          {m.credit_points} LP
                        </div>
                      </label>
                    );
                  })}
                </div>

                {filteredModules.length === 0 ? (
                  <div className="text-xs text-white/50 mt-3">
                    {dict.planner?.onboarding?.supplementary?.emptyFiltered ??
                      "No modules match your filters."}
                  </div>
                ) : null}

                {filteredModules.length > visibleModules.length ? (
                  <div className="mt-4">
                    <Button
                      type="button"
                      variant="ghost"
                      onClick={() =>
                        setVisibleCount((prev) => prev + 12)
                      }
                      className="text-slate-200/80 hover:text-slate-100"
                    >
                      {dict.planner?.onboarding?.supplementary?.showMore ??
                        "Show more"}
                    </Button>
                  </div>
                ) : null}
              </div>
            </div>

            <div className="rounded-2xl border border-white/10 bg-black/30 p-6 md:p-7 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
              <div className="text-sm font-semibold text-white/90 mb-4">
                {dict.planner?.onboarding?.supplementary?.customFormTitle ??
                  "Add a custom supplementary module"}
              </div>

              <form className="space-y-4" onSubmit={onCreateCustom}>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label className="text-white/80">
                      {dict.planner?.onboarding?.supplementary?.customCode ??
                        "Module code"}
                    </Label>
                    <Input
                      value={customForm.code}
                      onChange={(e) =>
                        setCustomForm((prev) => ({
                          ...prev,
                          code: e.target.value,
                        }))
                      }
                      placeholder="CS-999"
                      className="bg-white/5 border-white/10 text-white"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label className="text-white/80">
                      {dict.planner?.onboarding?.supplementary?.customTitleLabel ??
                        "Title"}
                    </Label>
                    <Input
                      value={customForm.title}
                      onChange={(e) =>
                        setCustomForm((prev) => ({
                          ...prev,
                          title: e.target.value,
                        }))
                      }
                      placeholder="My Custom Module"
                      className="bg-white/5 border-white/10 text-white"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label className="text-white/80">
                      {dict.planner?.onboarding?.supplementary
                        ?.customCreditPoints ?? "Credit points"}
                    </Label>
                    <Input
                      type="number"
                      min={1}
                      value={customForm.creditPoints}
                      onChange={(e) =>
                        setCustomForm((prev) => ({
                          ...prev,
                          creditPoints: e.target.value,
                        }))
                      }
                      placeholder="3"
                      className="bg-white/5 border-white/10 text-white"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label className="text-white/80">
                      {dict.planner?.onboarding?.supplementary?.customSemester ??
                        "Semester"}
                    </Label>
                    <Input
                      type="number"
                      min={1}
                      max={targetSemesters ?? undefined}
                      value={customForm.semester}
                      onChange={(e) =>
                        setCustomForm((prev) => ({
                          ...prev,
                          semester: e.target.value,
                        }))
                      }
                      placeholder="1"
                      className="bg-white/5 border-white/10 text-white"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label className="text-white/80">
                    {dict.planner?.onboarding?.supplementary?.customTypeLabel ??
                      "Type"}
                  </Label>
                  <select
                    value={customForm.moduleType}
                    onChange={(e) =>
                      setCustomForm((prev) => ({
                        ...prev,
                        moduleType: e.target.value,
                      }))
                    }
                    className="h-9 w-full rounded-md border border-white/10 bg-white/5 px-3 text-sm text-white/90 focus:outline-none focus:ring-2 focus:ring-teal-400/30"
                  >
                    {moduleTypeOptions.map((type) => (
                      <option
                        key={type}
                        value={type}
                        className="bg-[#0b1220] text-white"
                      >
                        {type}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <Label className="text-white/80">
                    {dict.planner?.onboarding?.supplementary?.customOfferedIn ??
                      "Offered in"}
                  </Label>
                  <select
                    value={customForm.offeredIn}
                    onChange={(e) =>
                      setCustomForm((prev) => ({
                        ...prev,
                        offeredIn: e.target.value,
                      }))
                    }
                    className="h-9 w-full rounded-md border border-white/10 bg-white/5 px-3 text-sm text-white/90 focus:outline-none focus:ring-2 focus:ring-teal-400/30"
                  >
                    {offeredInOptions.map((value) => (
                      <option
                        key={value}
                        value={value}
                        className="bg-[#0b1220] text-white"
                      >
                        {value}
                      </option>
                    ))}
                  </select>
                </div>

                {customError ? (
                  <div className="text-sm text-red-300/90">{customError}</div>
                ) : null}

                <Button
                  type="submit"
                  disabled={
                    !canCreateCustom ||
                    createCustomMutation.isPending ||
                    pickCustomMutation.isPending
                  }
                  className="bg-white/10 hover:bg-white/15 text-teal-50 border border-white/10 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {createCustomMutation.isPending || pickCustomMutation.isPending
                    ? dict.planner?.saving ?? "Saving…"
                    : dict.planner?.onboarding?.supplementary?.customAdd ??
                      "Add custom module"}
                </Button>
              </form>
            </div>

            <div className="flex justify-between gap-3 pt-2">
              <Button
                variant="ghost"
                onClick={() => clearSupplementaryMutation.mutate()}
                disabled={clearSupplementaryMutation.isPending}
                className="text-slate-200/80 hover:text-black hover:bg-teal-300"
              >
                {dict.planner?.back ?? "Back"}
              </Button>
              <Button
                onClick={onContinue}
                disabled={
                  !selected.size ||
                  saveMutation.isPending ||
                  clearSupplementaryMutation.isPending
                }
                className="bg-teal-500/15 hover:bg-teal-500/20 border border-teal-400/20 text-teal-50 disabled:opacity-50"
              >
                {saveMutation.isPending
                  ? dict.planner?.saving ?? "Saving…"
                  : dict.planner?.onboarding?.supplementary?.continue ??
                    dict.planner?.continue ??
                    "Continue"}
              </Button>
            </div>

          </>
        )}


      {isModalOpen && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
          <div className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#0b1220] p-5 shadow-[0_20px_80px_rgba(0,0,0,0.55)]">
            <div className="text-lg font-semibold text-white/90 mb-2">
              {dict.planner?.onboarding?.supplementary?.modalTitle ??
                "Validation"}
            </div>

            <div className="text-sm space-y-2 text-slate-100/90">
              {modalLines.map((l, i) => (
                <div key={i} className="opacity-90">
                  {l}
                </div>
              ))}

            {modalHtml && (
              <div
                className="rounded-xl border border-white/10 bg-white/[0.03] p-3"
                dangerouslySetInnerHTML={{ __html: modalHtml }}
              />
            )}

            {isCompleting && (
              <div className="mt-4 flex items-center gap-3 text-white/80">
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white/80" />
                <span>
                  {dict.planner?.onboarding?.supplementary?.finalizing ??
                    "Finalizing…"}
                </span>
              </div>
            )}
            </div>

            <div className="mt-4 flex justify-end gap-2">
              <Button
                variant="ghost"
                onClick={() => setIsModalOpen(false)}
                disabled={isCompleting}
                className="text-slate-200/80 hover:text-slate-100"
              >
                {dict.planner?.onboarding?.supplementary?.close ?? "Close"}
              </Button>
            </div>
          </div>
        </div>
      )}
      </GlowCardContent>
    </GlowCard>
  );
}
