"use client";

import * as React from "react";
import { Header } from "@/components/ui/header";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button/button";
import { useStudentMe } from "@/lib/queries/student/profile";
import { useValidateMe } from "@/lib/queries/student/ruleset";
import { useRuleset } from "@/lib/queries/catalog/ruleset";
import {
  useClearSpecialization,
  useSaveSpecModules,
} from "@/lib/queries/student/specialization";
import { useSpecializationDetail } from "@/lib/queries/catalog/specializations";
import type { LanguageProps } from "@/app/i18n/types";
import { pickLang } from "@/app/i18n/utils";
import { LoadingCard } from "@/components/ui/cards/loading";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";

/**
 * Walks any JSON value and collects strings that look like metric codes.
 * We treat:
 *   - { "var": "metrics.sum.spec.modules" } => metric code "sum.spec.modules"
 */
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

      // JSON-Logic "var": "metrics.sum.spec.modules"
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

export function SpecModulesStep({ lang, dict }: LanguageProps) {
  const { data: me } = useStudentMe();
  const specCode = me?.profile?.specialization_code ?? null;

  const {
    data: specDetail,
    isLoading: specLoading,
    error: specError,
  } = useSpecializationDetail(specCode);

  const saveMutation = useSaveSpecModules();
  const clearSpecMutation = useClearSpecialization();
  const validateMutation = useValidateMe();
  const rulesetMutation = useRuleset();
  const fetchRulesetRef = React.useRef(rulesetMutation.mutateAsync);

  React.useEffect(() => {
    fetchRulesetRef.current = rulesetMutation.mutateAsync;
  }, [rulesetMutation.mutateAsync]);

  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const [isModalOpen, setIsModalOpen] = React.useState(false);
  const [modalLines, setModalLines] = React.useState<string[]>([]);
  const [modalHtml, setModalHtml] = React.useState<string | null>(null);
  const [isCompleting, setIsCompleting] = React.useState(false);
  const [specRulesHtml, setSpecRulesHtml] = React.useState<string[]>([]);
  const [rulesLoading, setRulesLoading] = React.useState(false);
  const [rulesError, setRulesError] = React.useState<string | null>(null);
  const [requiredLp, setRequiredLp] = React.useState<number | null>(null);

  const modules = React.useMemo(
    () => specDetail?.modules ?? [],
    [specDetail?.modules]
  );
  const selectedModules = React.useMemo(() => {
    const arr = modules.filter((m) => selected.has(m.code));
    arr.sort((a, b) =>
      pickLang(lang, a.name_de, a.name_en).localeCompare(
        pickLang(lang, b.name_de, b.name_en)
      )
    );
    return arr;
  }, [modules, selected, lang]);

  const selectedLp = React.useMemo(() => {
    let sum = 0;
    for (const m of selectedModules) sum += m.credit_points ?? 0;
    return sum;
  }, [selectedModules]);

  const totalLp = selectedLp;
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

  const poCode = me?.profile?.po_code;

  React.useEffect(() => {
    if (!poCode) return;

    let alive = true;

    async function loadRules() {
      try {
        setRulesLoading(true);
        setRulesError(null);

        const ruleset = await fetchRulesetRef.current(poCode!);

        const specMetricCodes = new Set(
          (ruleset.metrics ?? [])
            .filter((m) => m.bucket_purpose === "SPEC_SELECTION")
            .map((m) => m.code)
        );

        const relevantConstraints = (ruleset.constraints ?? []).filter((c) => {
          const used = collectMetricCodesFromExpr(c.expr_jsonb);
          for (const metricCode of used) {
            if (specMetricCodes.has(metricCode)) return true;
          }
          return false;
        });

        const htmls = relevantConstraints
          .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))
          .map(
            (c) =>
              (lang === "de" ? c.message_template_de : c.message_template_en) ??
              ""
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
            ...collectMetricThresholdsFromExpr(c.expr_jsonb, specMetricCodes)
          );
        }
        const target = thresholds.length ? Math.max(...thresholds) : null;

        if (alive) {
          setSpecRulesHtml(htmls);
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
  }, [poCode, lang]);

  const toggle = (code: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });
  };

  async function onContinue() {
    const meNow = me;
    if (!meNow) return;

    const codes = Array.from(selected);

    setIsModalOpen(true);
    setModalHtml(null);
    setModalLines([
      dict.planner?.onboarding?.specModules?.validating ?? "Validating…",
    ]);

    try {
      // 1) persist student selection
      setModalLines((xs) => [
        ...xs,
        dict.planner?.onboarding?.specModules?.saving ?? "Saving selection…",
      ]);
      const saveResult = await saveMutation.mutateAsync(codes);

      // 2) validate plan (use server-side validation from save if present)
      setModalLines((xs) => [
        ...xs,
        dict.planner?.onboarding?.specModules?.runningRules ??
          "Running rule checks…",
      ]);
      const result =
        saveResult?.validation ?? (await validateMutation.mutateAsync(undefined));

      if (result.passed || (result.violations?.length ?? 0) === 0) {
        setModalLines((xs) => [
          ...xs,
          dict.planner?.onboarding?.specModules?.ok ?? "Looks good ",
        ]);
        // Keep the validation modal visible briefly before moving on
        setIsCompleting(true);
        await new Promise((resolve) => setTimeout(resolve, 900));
        setIsCompleting(false);
        return;
      }

      // 3) spec-only filtering
      const poCode = meNow.profile.po_code;
      const ruleset = await rulesetMutation.mutateAsync(poCode!);

      // Metrics that apply to SPEC_SELECTION
      const specMetricCodes = new Set(
        (ruleset.metrics ?? [])
          .filter((m) => m.bucket_purpose === "SPEC_SELECTION")
          .map((m) => m.code)
      );

      // Constraints that reference those metric codes
      const specConstraintKeys = new Set<string>();
      for (const c of ruleset.constraints ?? []) {
        const used = collectMetricCodesFromExpr(c.expr_jsonb);
        for (const metricCode of used) {
          if (specMetricCodes.has(metricCode)) {
            specConstraintKeys.add(c.key);
            break;
          }
        }
      }

      // Only show violations that match those keys
      const specViolations = (result.violations ?? []).filter((v) =>
        specConstraintKeys.has(v.key)
      );

      if (specViolations.length === 0) {
        // Validation failed but not spec-related → treat as pass for this step
        setModalLines((xs) => [
          ...xs,
          dict.planner?.onboarding?.specModules?.nonSpecFail ??
            "No specialization issues detected.",
        ]);
        setIsCompleting(true);
        await new Promise((resolve) => setTimeout(resolve, 900));
        setIsCompleting(false);
        return;
      }

      // Show human readable messages
      const first = specViolations[0];
      const html = lang === "de" ? first.message_de : first.message_en;
      setModalHtml(html ?? null);
      setModalLines([
        dict.planner?.onboarding?.specModules?.fixTitle ??
          "Please adjust your specialization modules:",
      ]);
      setIsCompleting(false);
    } catch (e) {
      setModalLines([String(e instanceof Error ? e.message : e)]);
      setIsCompleting(false);
    }
  }

  if (specLoading) {
    return (
      <div className="p-6">
        {dict.planner?.onboarding?.specModules?.loading ??
          "Loading specialization modules…"}
      </div>
    );
  }

  if (specError || !specDetail) {
    return (
      <LoadingCard
        loadingText={
          dict.planner?.onboarding?.specModules?.errorTitle ??
          "Could not load specialization."
        }
        subText={(specError as Error)?.message ?? "Unknown error"}
      />
    );
  }

  return (
  <GlowCard
    maxWidth="7xl"
  >
    <GlowCardContent className="space-y-8 p-6 md:p-8">
    <div className="space-y-8">
    <Header  title={dict.planner?.onboarding?.specModules?.title ??
          "Select your specialization courses"} subtitle={dict.planner?.onboarding?.specModules?.subtitle ??
          "Pick the modules you plan to take."}/>

    <Separator className="bg-white/10" />

    {/* Progress */}
    <div className="space-y-2">
        <div className="flex items-center justify-between text-sm">
          <div className="text-slate-200/80">
            {dict.planner?.onboarding?.specModules?.lpLabel ?? "Selected LP"}:{" "}
            <span className="font-semibold text-white tabular-nums">{totalLp}</span>
            {requiredLp ? (
              <span className="text-white/60"> / {requiredLp}</span>
            ) : null}
          </div>

          <div className="text-xs text-white/50">
            {dict.planner?.onboarding?.specModules?.progressHint ??
              "Tip: Aim for the required LP range."}
          </div>
        </div>
        <div className="text-xs text-white/60">
          {(dict.planner?.onboarding?.specModules?.planTotalLabel ??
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

    {/* Rules */}
    <div className="rounded-2xl border border-white/10 bg-black/30 p-6 md:p-7 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
      <div className="text-sm font-semibold text-white/90 mb-3">
        {dict.planner?.onboarding?.specModules?.rulesTitle ??
          "Rules for specialization selection"}
      </div>

      {rulesLoading && (
        <div className="text-sm text-slate-300/80">
          {dict.planner?.onboarding?.specModules?.rulesLoading ??
            "Loading rules…"}
        </div>
      )}

      {rulesError && (
        <div className="text-sm text-red-300/90">
          {(dict.planner?.onboarding?.specModules?.rulesError ??
            "Could not load rules:") +
            " " +
            rulesError}
        </div>
      )}

      {!rulesLoading && !rulesError && specRulesHtml.length === 0 && (
        <div className="text-sm text-slate-300/80">
          {dict.planner?.onboarding?.specModules?.rulesEmpty ??
            "No specialization constraints found for this PO."}
        </div>
      )}

      <div className="space-y-2">
        {specRulesHtml.map((html, idx) => (
          <div
            key={idx}
            className="rounded-xl border border-white/10 bg-white/[0.03] p-3 text-sm text-slate-100/90"
            dangerouslySetInnerHTML={{ __html: html }}
          />
        ))}
      </div>
    </div>

    {/* Main layout */}
    <div className="grid grid-cols-1 gap-5">
      {/* Right details table */}
      <div className="rounded-2xl border border-white/10 bg-black/30 p-5 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
        <div className="text-sm font-semibold text-white/90 mb-3">
          {dict.planner?.onboarding?.specModules?.detailsTitle ??
            "Selected modules"}
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/[0.02] overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-[760px] w-full text-sm">
              <thead className="bg-white/[0.04] text-white/70">
                <tr className="text-[12px] uppercase tracking-wide">
                  <th className="text-left py-3 px-4 w-[14%] border-b border-white/10">
                    {dict.planner?.onboarding?.specModules?.colSwsType ??
                      "SWS/Type"}
                  </th>
                  <th className="text-left py-3 px-4 w-[18%] border-b border-white/10">
                    {dict.planner?.onboarding?.specModules?.colModuleNo ??
                      "Module Number"}
                  </th>
                  <th className="text-left py-3 px-4 border-b border-white/10">
                    {dict.planner?.onboarding?.specModules?.colTitle ?? "Title"}
                  </th>
                  <th className="text-left py-3 px-4 w-[22%] border-b border-white/10">
                    {dict.planner?.onboarding?.specModules?.colOfferedIn ??
                      "Semester orientation, Location"}
                  </th>
                  <th className="text-right py-3 px-4 w-[16%] border-b border-white/10">
                    {dict.planner?.onboarding?.specModules?.colLpEffort ??
                      "LP (Effort)"}
                  </th>
                  <th className="text-right py-3 px-4 w-[10%] border-b border-white/10">
                    {dict.planner?.onboarding?.specModules?.colActions ??
                      "Actions"}
                  </th>
                </tr>
              </thead>

              <tbody>
                {selectedModules.length === 0 ? (
                  <tr>
                    <td className="py-10 px-4 text-white/55" colSpan={6}>
                      {dict.planner?.onboarding?.specModules?.emptySelection ??
                        "Select modules on the left to see them here."}
                    </td>
                  </tr>
                ) : (
                  selectedModules.map((m) => {
                    const swsType = (m.workload ?? "").trim() ? m.workload : "—";
                    const offered = (m.offered_in ?? "").trim() ? m.offered_in : "—";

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
                            {pickLang(lang, m.name_de, m.name_en) || m.code}
                          </div>

                          {m.url ? (
                            <a
                              href={m.url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-xs text-teal-300/90 hover:text-teal-200 underline underline-offset-2"
                            >
                              {dict.planner?.onboarding?.specModules?.moduleLink ??
                                "Module page"}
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
                            {dict.planner?.onboarding?.specModules?.remove ??
                              "Remove"}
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
                  {dict.planner?.onboarding?.specModules?.total ?? "Total LP"}:
                </div>
                <div className="font-semibold text-white tabular-nums">
                  {totalLp}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Left list */}
      <div className="rounded-2xl border border-white/10 bg-black/30 p-5 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
        <div className="text-sm font-semibold text-white/90 mb-3">
          {dict.planner?.onboarding?.specModules?.listTitle ?? "Modules"}
        </div>

        <div className="space-y-2">
          {modules.map((m) => {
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
                  <div className="text-xs text-white/50 font-mono">{m.code}</div>
                </div>

                <div className="text-sm text-white/80 tabular-nums">
                  {m.credit_points} LP
                </div>
              </label>
            );
          })}
        </div>
      </div>
    </div>

    {/* Actions */}
    <div className="flex justify-between gap-3 pt-2">
      <Button
        variant="ghost"
        onClick={() => clearSpecMutation.mutate()}
        disabled={clearSpecMutation.isPending}
        className="text-slate-200/80 hover:text-black hover:bg-teal-300"
      >
        {dict.planner?.back ?? "Back"}
      </Button>
      <Button
        onClick={onContinue}
        disabled={
          saveMutation.isPending ||
          validateMutation.isPending ||
          clearSpecMutation.isPending
        }
        className="
          bg-teal-500/15 hover:bg-teal-500/20
          border border-teal-400/20
          text-teal-50
          disabled:opacity-50
        "
      >
        {dict.planner?.onboarding?.specModules?.continue ?? "Continue"}
      </Button>
    </div>

    {/* Validation modal */}
    {isModalOpen && (
      <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
        <div className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#0b1220] p-5 shadow-[0_20px_80px_rgba(0,0,0,0.55)]">
          <div className="text-lg font-semibold text-white/90 mb-2">
            {dict.planner?.onboarding?.specModules?.modalTitle ?? "Validation"}
          </div>

          <div className="text-sm space-y-2 text-slate-100/90">
            {modalLines.map((l, i) => (
              <div key={i} className="opacity-90">
                {l}
              </div>
            ))}

            {modalHtml && (
              <div
                className="mt-3 p-3 rounded-xl border border-white/10 bg-white/[0.03]"
                dangerouslySetInnerHTML={{ __html: modalHtml }}
              />
            )}

            {isCompleting && (
              <div className="mt-4 flex items-center gap-3 text-white/80">
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white/80" />
                <span>
                  {dict.planner?.onboarding?.specModules?.finalizing ??
                    "Finalizing…"}
                </span>
              </div>
            )}
          </div>

          <div className="flex justify-end mt-4 gap-2">
            <Button
              onClick={() => setIsModalOpen(false)}
              className="
                bg-white/10 hover:bg-white/15
                border border-white/10
                text-slate-100
              "
            >
              {dict.planner?.onboarding?.specModules?.close ?? "Close"}
            </Button>
          </div>
        </div>
      </div>
    )}
    </div>
    </GlowCardContent>
  </GlowCard>
  );
}
