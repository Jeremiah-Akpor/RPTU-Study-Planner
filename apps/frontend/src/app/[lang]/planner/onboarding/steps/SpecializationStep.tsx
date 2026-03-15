"use client";

import * as React from "react";
import { motion } from "framer-motion";

import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button/button";

import { useStudentMe } from "@/lib/queries/student/profile";
import { useSpecializationsByPo } from "@/lib/queries/catalog/specializations";
import {
  useSetSpecialization,
} from "@/lib/queries/student/specialization";
import { useResetProgram } from "@/lib/queries/student/program";
import type { SpecializationItem } from "@/lib/api/schemas/catalog/specialization";
import type { LanguageProps } from "@/app/i18n/types";
import { pickLang } from "@/app/i18n/utils";
import { renderRichText } from "@/lib/textRender";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { Header } from "@/components/ui/header";

export function SpecializationStep({ dict, lang }: LanguageProps) {
  const { data: me } = useStudentMe();
  const poCode = (me?.profile.po_code ?? "").trim();

  const { data, isLoading, error } = useSpecializationsByPo(poCode);
  const save = useSetSpecialization();
  const resetProgram = useResetProgram();

  const [selectedKey, setSelectedKey] = React.useState<string>("");

  // Pick default selection once list loads
  React.useEffect(() => {
    if (!selectedKey && data?.items?.length) {
      const existing = me?.profile.specialization_code ?? "";
      if (existing) setSelectedKey(existing);
      else setSelectedKey(data.items[0].key);
    }
  }, [data?.items, me?.profile.specialization_code, selectedKey]);

  const selected: SpecializationItem | undefined =
    data?.items.find((x) => x.key === selectedKey) ?? data?.items?.[0];

  const canContinue = Boolean(selected?.key) && !save.isPending;

  return (
    <GlowCard maxWidth="7xl">
      <GlowCardContent className="p-8 md:p-10 space-y-8">
        {/* Header */}
        <Header
          title={dict.planner.onboarding.specialization.title}
          subtitle={dict.planner.onboarding.specialization.subtitle}
        />

        <Separator className="bg-white/10" />

        {/* Main 2-column layout */}
        <div className="grid grid-cols-1 md:grid-cols-[380px_1fr] gap-6">
          {/* Left: list */}
          <div className="rounded-2xl border border-white/10  p-2 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
            {isLoading ? (
              <div className="text-sm text-slate-300/80">
                {dict.planner.onboarding.specialization.loading}
              </div>
            ) : error ? (
              <div className="text-sm text-red-400">
                {(error as Error).message ||
                  dict.planner.onboarding.specialization.loadError}
              </div>
            ) : (
              <div className="space-y-2">
                {data?.items.map((s) => {
                  const label = pickLang(lang, s.name_de, s.name_en) || s.key;
                  const active = s.key === selectedKey;

                  return (
                    <motion.button
                      key={s.key}
                      type="button"
                      onClick={() => setSelectedKey(s.key)}
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.99 }}
                      className={[
                        "w-full flex items-center gap-3 rounded-xl border px-3 py-3 text-left transition",
                        "focus:outline-none focus:ring-2 focus:ring-teal-400/30",
                        active
                          ? "border-teal-400/35 bg-teal-500/10"
                          : "border-white/10 hover:bg-white/5",
                      ].join(" ")}
                    >
                      {/* radio dot */}
                      <span
                        className={[
                          "h-4 w-4 rounded-full border flex items-center justify-center",
                          active ? "border-teal-300/80" : "border-white/30",
                        ].join(" ")}
                      >
                        <span
                          className={[
                            "h-2.5 w-2.5 rounded-full",
                            active ? "bg-teal-300" : "bg-transparent",
                          ].join(" ")}
                        />
                      </span>

                      <span className="text-sm font-medium text-slate-100/90">
                        {label}
                      </span>
                    </motion.button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Right: details */}
          <div className="rounded-2xl border border-white/10 bg-black/30 p-2 md:p-7 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
            {!selected ? (
              <div className="text-sm text-slate-300/80">
                {dict.planner.onboarding.specialization.noSelection}
              </div>
            ) : (
              <>
                <div className=" gap-4">
                  <div>
                    <div className="text-lg font-semibold text-white/90">
                      {pickLang(lang, selected.name_de, selected.name_en) ||
                        selected.key}
                    </div>

                    <div className="text-sm text-slate-300/80 mt-1">
                      {dict.planner.onboarding.specialization.coordinatorLabel}:{" "}
                      {selected.specialization_coordinator?.trim() ||
                        dict.planner.onboarding.specialization
                          .coordinatorUnknown}
                    </div>
                  </div>

                  <div className="text-xs text-slate-300/70 font-mono">
                    {selected.key}
                  </div>
                </div>

                <Separator className="my-5 bg-white/10" />

                {/* Description */}
                <div className="space-y-2">
                  <div className="text-sm font-medium text-slate-100/90">
                    {dict.planner.onboarding.specialization.objectivesLabel}
                  </div>
                  {renderRichText(
                    pickLang(
                      lang,
                      selected.description_de,
                      selected.description_en
                    ) || dict.planner.onboarding.specialization.noDescription,
                    "prose prose-invert prose-sm max-w-none text-slate-100/85"
                  )}
                </div>

                <Separator className="my-5 bg-white/10" />

                {/* Career opportunities */}
                <div className="space-y-2">
                  <div className="text-sm font-medium text-slate-100/90">
                    {dict.planner.onboarding.specialization.careerLabel}
                  </div>
                  <div className="text-sm leading-relaxed text-slate-100/85 whitespace-pre-wrap">
                    {(selected.career_opportunities ?? "").trim() ||
                      dict.planner.onboarding.specialization.noCareerInfo}
                  </div>
                </div>

                <div className="mt-6 flex justify-between gap-3">
                  <motion.div
                    whileHover={!resetProgram.isPending ? { y: -1 } : undefined}
                    whileTap={!resetProgram.isPending ? { scale: 0.98 } : undefined}
                  >
                    <Button
                      variant="ghost"
                      disabled={resetProgram.isPending}
                      onClick={() => resetProgram.mutate()}
                      className="text-slate-200/80 hover:text-black hover:bg-teal-500"
                    >
                      {dict.planner.back ?? "Back"}
                    </Button>
                  </motion.div>
                  <motion.div
                    whileHover={canContinue ? { y: -1 } : undefined}
                    whileTap={canContinue ? { scale: 0.98 } : undefined}
                  >
                    <Button
                      disabled={!canContinue}
                      onClick={() =>
                        save.mutate({ specialization_key: selected.key })
                      }
                      className="
                              bg-teal-500/15 hover:bg-teal-500/20
                              border border-teal-400/20
                              text-teal-50
                              disabled:opacity-50
                            "
                    >
                      {save.isPending
                        ? dict.planner.saving
                        : dict.planner.continue}
                    </Button>
                  </motion.div>
                </div>

                {save.isError ? (
                  <div className="text-sm text-red-400 mt-3">
                    {(save.error as Error).message}
                  </div>
                ) : null}
              </>
            )}
          </div>
        </div>
      </GlowCardContent>
    </GlowCard>
  );
}
