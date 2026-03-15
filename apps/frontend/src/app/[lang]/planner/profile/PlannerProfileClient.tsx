"use client";

import * as React from "react";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useRouter } from "next/navigation";
import {
  useDeleteStudentAccount,
  useStudentMe,
  useUpdateStudentIdentity,
  useUpdateStudentProfile,
} from "@/lib/queries/student/profile";
import { useQuery } from "@tanstack/react-query";
import { getModuleReplacements } from "@/lib/api/client/student";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";
import type { LanguageProps } from "@/app/i18n/types";
import type { StudentMe } from "@/lib/api/schemas/student";
import type { AuthMode } from "@/lib/api/schemas/auth";

type PlannerProfileClientProps = LanguageProps & {
  initialMe: StudentMe;
  authMode: AuthMode;
};

export function PlannerProfileClient({
  dict,
  lang,
  initialMe,
  authMode,
}: PlannerProfileClientProps) {
  const { data } = useStudentMe();
  const me = data ?? initialMe;
  const updateProfileMutation = useUpdateStudentProfile();
  const updateIdentityMutation = useUpdateStudentIdentity();
  const deleteMutation = useDeleteStudentAccount();
  const router = useRouter();
  const { creditLabelText, formatDate } = usePlannerSettings();
  const withCreditLabel = React.useCallback(
    (label: string) => label.replace("CP", creditLabelText),
    [creditLabelText]
  );
  const planTotalCp = React.useMemo(() => {
    const items = me?.plan?.items ?? [];
    const catalog = me?.plan?.catalog ?? {};
    const custom = me?.plan?.custom ?? {};
    return items.reduce((sum, item) => {
      const info =
        item.ref.kind === "catalog"
          ? catalog[item.ref.code]
          : custom[item.ref.code];
      return sum + Number(info?.credit_points ?? 0);
    }, 0);
  }, [me?.plan]);

  const [targetSemesters, setTargetSemesters] = React.useState<string>(() =>
    me?.profile?.target_semesters ? String(me.profile.target_semesters) : ""
  );
  const [currentSemester, setCurrentSemester] = React.useState<string>(() =>
    me?.profile?.current_semester ? String(me.profile.current_semester) : ""
  );
  const [avgCp, setAvgCp] = React.useState<string>(() =>
    me?.profile?.avg_cp_per_semester
      ? String(me.profile.avg_cp_per_semester)
      : ""
  );
  const [firstName, setFirstName] = React.useState<string>(() => me?.profile?.first_name ?? "");
  const [lastName, setLastName] = React.useState<string>(() => me?.profile?.last_name ?? "");
  const [email, setEmail] = React.useState<string>(() => me?.profile?.email ?? "");
  const [matriculation, setMatriculation] = React.useState<string>(() =>
    me?.profile?.matriculation_number ?? ""
  );
  const [formError, setFormError] = React.useState<string | null>(null);
  const [identityError, setIdentityError] = React.useState<string | null>(null);
  const [pendingAvgCp, setPendingAvgCp] = React.useState<number | null>(null);
  const [pendingTarget, setPendingTarget] = React.useState<number | null>(null);

  React.useEffect(() => {
    setTargetSemesters(
      me?.profile?.target_semesters ? String(me.profile.target_semesters) : ""
    );
    setCurrentSemester(
      me?.profile?.current_semester ? String(me.profile.current_semester) : ""
    );
    setAvgCp(
      me?.profile?.avg_cp_per_semester
        ? String(me.profile.avg_cp_per_semester)
        : ""
    );
    setFirstName(me?.profile?.first_name ?? "");
    setLastName(me?.profile?.last_name ?? "");
    setEmail(me?.profile?.email ?? "");
    setMatriculation(me?.profile?.matriculation_number ?? "");
  }, [
    me?.profile?.target_semesters,
    me?.profile?.avg_cp_per_semester,
    me?.profile?.current_semester,
    me?.profile?.first_name,
    me?.profile?.last_name,
    me?.profile?.email,
    me?.profile?.matriculation_number,
  ]);

  const onSaveIdentity = async (event: React.FormEvent) => {
    event.preventDefault();
    setIdentityError(null);

    const normalize = (value: string) => value.trim();
    const payload = {
      matriculation_number: normalize(matriculation) || undefined,
    };

    try {
      if (authMode === "local") {
        await updateIdentityMutation.mutateAsync({
          ...payload,
          first_name: normalize(firstName) || undefined,
          last_name: normalize(lastName) || undefined,
          email: normalize(email) || undefined,
        });
        return;
      }

      await updateIdentityMutation.mutateAsync(payload);
    } catch {
      setIdentityError(
        dict.planner?.profilePage?.identitySaveError ??
          "Unable to save identity details."
      );
    }
  };

  const onSave = async (event: React.FormEvent) => {
    event.preventDefault();
    setFormError(null);

    const target =
      targetSemesters.trim().length > 0
        ? Number.parseInt(targetSemesters, 10)
        : null;
    const avg =
      avgCp.trim().length > 0 ? Number.parseInt(avgCp, 10) : null;
    const current =
      currentSemester.trim().length > 0
        ? Number.parseInt(currentSemester, 10)
        : null;

    if (targetSemesters.trim().length > 0) {
      if (!(typeof target === "number" && Number.isFinite(target) && target > 0)) {
        setFormError(
          dict.planner?.profilePage?.invalidTarget ?? "Target semesters must be positive."
        );
        return;
      }
    }
    if (avgCp.trim().length > 0 && (avg === null || !Number.isFinite(avg) || avg <= 0)) {
      setFormError(
        withCreditLabel(
          dict.planner?.profilePage?.invalidAvg ?? "Average CP must be positive."
        )
      );
      return;
    }
    if (currentSemester.trim().length > 0 && !(typeof current === "number" && Number.isFinite(current) && current > 0)) {
      setFormError(
        dict.planner?.profilePage?.invalidCurrent ?? "Current semester must be positive."
      );
      return;
    }

    if (avg && planTotalCp > 0) {
      const impliedTarget = Math.max(1, Math.ceil(planTotalCp / avg));
      setPendingAvgCp(avg);
      setPendingTarget(impliedTarget);
      return;
    }

    await updateProfileMutation.mutateAsync({
      target_semesters: target,
      avg_cp_per_semester: avg,
      current_semester: current,
    });
  };

  const onConfirmRegenerate = async () => {
    if (!pendingAvgCp || !pendingTarget) return;
    const current =
      currentSemester.trim().length > 0
        ? Number.parseInt(currentSemester, 10)
        : null;
    await updateProfileMutation.mutateAsync({
      target_semesters: pendingTarget,
      avg_cp_per_semester: pendingAvgCp,
      current_semester: current,
      regenerate_plan: true,
    });
    setPendingAvgCp(null);
    setPendingTarget(null);
  };

  const onCancelRegenerate = () => {
    setPendingAvgCp(null);
    setPendingTarget(null);
  };

  const onDeleteData = async () => {
    const msg =
      dict.planner?.profilePage?.dangerConfirm ??
      "This will delete your entire planner data. Continue?";
    if (!window.confirm(msg)) return;
    await deleteMutation.mutateAsync();
    router.replace(`/${lang}/login`);
  };

  const replacementsQuery = useQuery({
    queryKey: ["student.replacements"],
    queryFn: getModuleReplacements,
  });
  const replacements = replacementsQuery.data?.items ?? [];
  const catalogMap = React.useMemo(() => me?.plan?.catalog ?? {}, [me?.plan?.catalog]);
  const customMap = React.useMemo(() => me?.plan?.custom ?? {}, [me?.plan?.custom]);
  const nameForCode = React.useCallback(
    (
      code: string,
      names?: {
        name_en?: string | null;
        name_de?: string | null;
      }
    ) => {
      if (names) {
        const primary = lang === "de" ? names.name_de : names.name_en;
        const fallback = lang === "de" ? names.name_en : names.name_de;
        if (primary || fallback) return primary || fallback || code;
      }
      const entry = catalogMap[code];
      if (entry) {
        const primary = lang === "de" ? entry.name_de : entry.name_en;
        const fallback = lang === "de" ? entry.name_en : entry.name_de;
        return primary || fallback || code;
      }
      const custom = customMap[code];
      if (custom?.title) return custom.title;
      return code;
    },
    [catalogMap, customMap, lang]
  );

  return (
    <div className="space-y-8">
      <GlowCard maxWidth="7xl">
        <GlowCardContent className="p-6 md:p-10 space-y-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-[0.28em] text-teal-200/70">
                {dict.planner?.profilePage?.eyebrow ?? "Profile settings"}
              </p>
              <h1 className="text-2xl md:text-3xl font-semibold text-white/90">
                {me.profile?.name ?? "Profile"}
              </h1>
              <p className="text-sm text-white/60 max-w-2xl">
                {dict.planner?.sidebar?.descriptions?.profile ??
                  "Update your program, targets, and personal details."}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge className="bg-white/10 text-white/80 border border-white/15">
                {me?.profile?.program_code || "—"}
              </Badge>
              <Badge className="bg-white/10 text-white/80 border border-white/15">
                {me?.profile?.po_code || "—"}
              </Badge>
              {me?.profile?.specialization_code ? (
                <Badge className="bg-teal-400/20 text-teal-100 border border-teal-300/40">
                  {me.profile.specialization_code}
                </Badge>
              ) : null}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <div className="text-xs text-white/50">
                {dict.planner?.profilePage?.startingSemester ?? "Starting semester"}
              </div>
              <div className="text-lg font-semibold text-white/90 tabular-nums">
                {me?.profile?.starting_semester || "—"}
              </div>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <div className="text-xs text-white/50">
                {dict.planner?.profilePage?.currentSemester ?? "Current semester"}
              </div>
              <div className="text-lg font-semibold text-white/90 tabular-nums">
                {me?.profile?.current_semester ?? 1}
              </div>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3">
              <div className="text-xs text-white/50">
                {dict.planner?.profilePage?.matriculation ?? "Matriculation number"}
              </div>
              <div className="text-lg font-semibold text-white/90 tabular-nums">
                {me?.profile?.matriculation_number || "—"}
              </div>
            </div>
          </div>
        </GlowCardContent>
      </GlowCard>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-white/90">
            {dict.planner?.profilePage?.identityTitle ?? "Identity details"}
          </h2>
          <p className="text-sm text-white/50">
            {authMode === "local"
              ? dict.planner?.profilePage?.identityHintLocal ??
                "Update the details used on your exports and profile."
              : dict.planner?.profilePage?.identityHintOidc ??
                "Your account details are managed by your login provider. You can update the matriculation number here."}
          </p>
        </div>

        <form onSubmit={onSaveIdentity} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {authMode === "local" ? (
            <>
              <div className="space-y-2">
                <label className="text-xs text-white/70">
                  {dict.planner?.profilePage?.firstNameLabel ?? "First name"}
                </label>
                <Input
                  value={firstName}
                  onChange={(event) => setFirstName(event.target.value)}
                  className="bg-white/5 border-white/10 text-white"
                />
              </div>
              <div className="space-y-2">
                <label className="text-xs text-white/70">
                  {dict.planner?.profilePage?.lastNameLabel ?? "Last name"}
                </label>
                <Input
                  value={lastName}
                  onChange={(event) => setLastName(event.target.value)}
                  className="bg-white/5 border-white/10 text-white"
                />
              </div>
              <div className="space-y-2 md:col-span-2">
                <label className="text-xs text-white/70">
                  {dict.planner?.profilePage?.emailLabel ?? "Email"}
                </label>
                <Input
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className="bg-white/5 border-white/10 text-white"
                />
              </div>
            </>
          ) : null}
            <div className="space-y-2">
            <label className="text-xs text-white/70">
              {dict.planner?.profilePage?.matriculation ?? "Matriculation number"}
            </label>
            <Input
              value={matriculation}
              onChange={(event) => setMatriculation(event.target.value)}
              className="bg-white/5 border-white/10 text-white"
              maxLength={10}
              type="number"
            />
            </div>
          {identityError ? (
            <div className="text-xs text-rose-300 md:col-span-2">
              {identityError}
            </div>
          ) : null}
          <div className="md:col-span-2 flex justify-end">
            <Button
              type="submit"
              disabled={updateIdentityMutation.isPending}
              className="bg-teal-400/20 text-teal-100 border border-teal-300/40 hover:bg-teal-400/30"
            >
              {updateIdentityMutation.isPending
                ? dict.planner?.saving ?? "Saving…"
                : dict.planner?.profilePage?.identitySave ?? "Save identity"}
            </Button>
          </div>
        </form>
      </div>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-white/90">
            {dict.planner?.profilePage?.targetsTitle ?? "Study targets"}
          </h2>
          <p className="text-sm text-white/50">
            {dict.planner?.profilePage?.targetsHint ??
              "Adjust your target timeline and average workload."}
          </p>
        </div>

        <form onSubmit={onSave} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-xs text-white/70">
              {dict.planner?.profilePage?.currentSemesterLabel ??
                "Current semester"}
            </label>
            <Input
              type="number"
              min={1}
              value={currentSemester}
              onChange={(event) => setCurrentSemester(event.target.value)}
              className="bg-white/5 border-white/10 text-white"
            />
          </div>
          <div className="space-y-2">
            <label className="text-xs text-white/70">
              {dict.planner?.profilePage?.targetSemestersLabel ?? "Target semesters"}
            </label>
            <Input
              type="number"
              min={1}
              value={targetSemesters}
              onChange={(event) => setTargetSemesters(event.target.value)}
              className="bg-white/5 border-white/10 text-white"
            />
          </div>
          <div className="space-y-2">
            <label className="text-xs text-white/70">
              {withCreditLabel(
                dict.planner?.profilePage?.avgCpLabel ??
                  "Average CP per semester"
              )}
            </label>
            <Input
              type="number"
              min={1}
              value={avgCp}
              onChange={(event) => setAvgCp(event.target.value)}
              className="bg-white/5 border-white/10 text-white"
            />
          </div>
          {formError ? (
            <div className="text-xs text-rose-300 md:col-span-2">
              {formError}
            </div>
          ) : null}
          <div className="md:col-span-2 flex justify-end">
            <Button
              type="submit"
              disabled={updateProfileMutation.isPending}
              className="bg-teal-400/20 text-teal-100 border border-teal-300/40 hover:bg-teal-400/30"
            >
              {updateProfileMutation.isPending
                ? dict.planner?.saving ?? "Saving…"
                : dict.planner?.profilePage?.save ?? "Save changes"}
            </Button>
          </div>
        </form>
      </div>

      {pendingAvgCp && pendingTarget ? (
        <GlowCard maxWidth="7xl">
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

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-white/90">
            {dict.planner?.profilePage?.replacementHistoryTitle ??
              "Replacement history"}
          </h2>
          <p className="text-sm text-white/50">
            {dict.planner?.profilePage?.replacementHistoryHint ??
              "Track module replacements applied to your plan."}
          </p>
        </div>
        {replacements.length === 0 ? (
          <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4 text-sm text-white/60">
            {dict.planner?.profilePage?.replacementHistoryEmpty ??
              "No replacements yet."}
          </div>
        ) : (
          <div className="space-y-3">
            {replacements.map((entry) => {
              const fromName = nameForCode(entry.from_module_code, {
                name_en: entry.from_module_name_en ?? undefined,
                name_de: entry.from_module_name_de ?? undefined,
              });
              const toName = nameForCode(entry.to_module_code, {
                name_en: entry.to_module_name_en ?? undefined,
                name_de: entry.to_module_name_de ?? undefined,
              });
              return (
              <div
                key={entry.id}
                className="rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold text-white/90">
                      {fromName} → {toName}
                    </div>
                    <div className="text-xs text-white/50">
                      {formatDate(entry.created_at)}
                    </div>
                    <div className="text-xs text-white/50">
                      {fromName} ({entry.from_module_code}) → {toName} (
                      {entry.to_module_code})
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {entry.from_bucket_key ? (
                      <Badge className="bg-white/10 text-white/80 border border-white/15">
                        {entry.from_bucket_key}
                      </Badge>
                    ) : null}
                    {entry.to_bucket_key ? (
                      <Badge className="bg-white/10 text-white/80 border border-white/15">
                        {entry.to_bucket_key}
                      </Badge>
                    ) : null}
                    {entry.transfer_exam_state ? (
                      <Badge className="bg-white/10 text-white/80 border border-white/15">
                        {dict.planner?.profilePage?.replacementTransferLabel ??
                          "Transfer attempts"}
                      </Badge>
                    ) : null}
                    {entry.irreversible ? (
                      <Badge className="bg-amber-400/20 text-amber-100 border border-amber-300/40">
                        {dict.planner?.profilePage?.replacementIrreversibleLabel ??
                          "Irreversible"}
                      </Badge>
                    ) : null}
                    {entry.is_active ? (
                      <Badge className="bg-teal-400/20 text-teal-100 border border-teal-300/40">
                        {dict.planner?.profilePage?.replacementActiveLabel ??
                          "Active"}
                      </Badge>
                    ) : null}
                  </div>
                </div>
                {entry.notes ? (
                  <div className="mt-2 text-xs text-white/60">
                    {entry.notes}
                  </div>
                ) : null}
              </div>
            );
            })}
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-white/90">
            {dict.planner?.settings?.privacyTitle ?? "Data & privacy"}
          </h2>
          <Badge className="bg-white/10 text-white/70 border border-white/15 text-[11px] uppercase tracking-[0.2em]">
            {dict.planner?.settings?.privacyBadge ?? "Local first"}
          </Badge>
        </div>
        <p className="text-sm text-white/60">
          {dict.planner?.settings?.privacyHint ??
            "Manage your data footprint and export options."}
        </p>
        <div className="rounded-lg border border-white/10 bg-white/[0.04] px-3 py-3 text-sm text-white/80">
          <div className="text-xs uppercase tracking-[0.2em] text-white/50">
            {dict.planner?.settings?.privacyExportLabel ?? "Export"}
          </div>
          <div className="mt-2 text-white/80">
            {dict.planner?.settings?.privacyExportValue ?? "CSV / PDF versions of Supplementary and Specialization Study Plans."}
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button
              asChild
              className="bg-white/10 text-white/80 border border-white/15 hover:bg-white/20"
            >
              <a href="/api/student/me/exports/exam-plan.csv">
                {dict.planner?.profilePage?.exportCsv ?? "Export CSV"}
              </a>
            </Button>
            <Button
              asChild
              variant="ghost"
              className="text-white/80 hover:text-white hover:bg-white/10"
            >
              <a
                href="/api/student/me/exports/exam-plan.pdf"
                target="_blank"
                rel="noreferrer"
              >
                {dict.planner?.profilePage?.exportPdf ?? "Export PDF"}
              </a>
            </Button>
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-rose-500/30 bg-gradient-to-br from-[#1b0b10] via-[#14080c] to-[#0f0609] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)] space-y-3">
        <div>
          <h2 className="text-lg font-semibold text-rose-100">
            {dict.planner?.profilePage?.dangerTitle ?? "Danger zone"}
          </h2>
          <p className="text-sm text-rose-200/70">
            {dict.planner?.profilePage?.dangerHint ??
              "Delete all planner data and reset onboarding progress."}
          </p>
        </div>
        <div className="flex justify-end">
          <Button
            type="button"
            onClick={onDeleteData}
            disabled={deleteMutation.isPending}
            className="bg-rose-500/20 text-rose-100 border border-rose-400/40 hover:bg-rose-500/30"
          >
            {deleteMutation.isPending
              ? dict.planner?.saving ?? "Saving…"
              : dict.planner?.profilePage?.dangerAction ?? "Delete all data"}
          </Button>
        </div>
      </div>
    </div>
  );
}
