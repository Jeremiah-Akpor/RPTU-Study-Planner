"use client";

import * as React from "react";
import { motion } from "framer-motion";

import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button/button";
import { Separator } from "@/components/ui/separator";

import { usePrograms } from "@/lib/queries/catalog/program";
import { useSetProgram } from "@/lib/queries/student/program";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { Header } from "@/components/ui/header";
import type { LanguageProps } from "@/app/i18n/types";



function formatSemester(year: number, term: "W" | "S") {
  return `${year}${term}`;
}

export function ProgramStep({ dict }: LanguageProps) {
  const { data, isLoading, error } = usePrograms();
  const setProgram = useSetProgram();

  const [programCode, setProgramCode] = React.useState("");
  const [year, setYear] = React.useState(() => new Date().getFullYear());
  const [term, setTerm] = React.useState<"W" | "S">("W");
  const [matriculation, setMatriculation] = React.useState("");
  const [targetSemesters, setTargetSemesters] = React.useState(6);

  const startingSemester = formatSemester(year, term);

  // matriculation is now optional
  const canSubmit =
    programCode.trim().length > 0 &&
    startingSemester.trim().length > 0 &&
    !setProgram.isPending;

  return (

        <GlowCard maxWidth="7xl">
          <GlowCardContent className="p-8 md:p-10 space-y-8">
              {/* Header */}
              
              <Header
                title={dict.planner.onboarding.program.title}
                subtitle={dict.planner.onboarding.program.subtitle}
              />

              <Separator className="bg-white/10" />

              {/* Inner form card */}
              <div className="rounded-2xl border border-white/10 bg-black/30 p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]">
                <div className="space-y-6">
                  {/* Program */}
                  <div className="space-y-2">
                    <div className="text-sm font-medium text-slate-100/90">
                      {dict.planner.onboarding.program.programLabel}
                    </div>

                    {isLoading ? (
                      <div className="text-sm text-slate-300/80">
                        {dict.planner.onboarding.program.loadingPrograms}
                      </div>
                    ) : error ? (
                      <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm">
                        <div className="font-medium text-red-400">
                          {dict.planner.onboarding.program.programLoadError}
                        </div>
                        <div className="opacity-80 mt-1 text-red-300">
                          {(error as Error).message}
                        </div>
                      </div>
                    ) : (
                      <select
                        className="
                          w-full h-10 rounded-lg
                          bg-[#0b1220]
                          border border-white/15
                          px-3 text-sm text-slate-100
                          focus:outline-none focus:ring-2 focus:ring-teal-400/30
                        "
                        value={programCode}
                        onChange={(e) => setProgramCode(e.target.value)}
                      >
                        <option value="">
                          {dict.planner.onboarding.program.programPlaceholder}
                        </option>
                        {data?.items.map((p) => (
                          <option key={p.code} value={p.code}>
                            {p.name} ({p.code})
                          </option>
                        ))}
                      </select>
                    )}
                  </div>

                  {/* Semester + Matriculation */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <div className="text-sm font-medium text-slate-100/90">
                        {dict.planner.onboarding.program.semesterLabel}
                      </div>

                      {/* <div className="flex gap-2"> */}
                        <select
                          className="
                            h-10 rounded-lg
                            bg-[#0b1220]
                            border border-white/15
                            px-3 text-sm text-slate-100
                            focus:outline-none focus:ring-2 focus:ring-teal-400/30
                          "
                          value={term}
                          onChange={(e) =>
                            setTerm(e.target.value as "W" | "S")
                          }
                        >
                          <option value="W">
                            {dict.planner.onboarding.program.winter}
                          </option>
                          <option value="S">
                            {dict.planner.onboarding.program.summer}
                          </option>
                        </select>

                        
                        <Input
                          type="number"
                          value={year}
                          onChange={(e) => setYear(Number(e.target.value))}
                          min={2000}
                          max={2100}
                          className="
                            bg-[#0b1220]
                            border-white/15
                            text-slate-100
                            placeholder:text-slate-400/70
                            focus-visible:ring-teal-400/30
                          "
                        />
                      {/* </div> */}

                      <div className="text-xs text-slate-300/70">
                        {dict.planner.onboarding.program.semesterPreview}:{" "}
                        <span className="font-mono text-slate-100">
                          {startingSemester}
                        </span>
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div className="text-sm font-medium text-slate-100/90">
                        {dict.planner.onboarding.program.matriculationLabel}
                        <span className="ml-2 text-xs text-slate-300/70">
                          ({dict.planner.onboarding.program.optional ?? "optional"})
                        </span>
                      </div>

                      
                      <Input
                        value={matriculation}
                        onChange={(e) => setMatriculation(e.target.value)}
                        placeholder={dict.planner.onboarding.program.matriculationPlaceholder}
                        maxLength={10}
                        type="number"
                        className="
                          bg-[#0b1220]
                          border-white/15
                          text-slate-100
                          placeholder:text-slate-400/70
                          focus-visible:ring-teal-400/30
                        "
                      />

                      <div className="text-xs text-slate-300/70">
                        {dict.planner.onboarding.program.matriculationHelp}
                      </div>
                    </div>
                  </div>

                  {/* Target semesters */}
                  <div className="space-y-2">
                    <div className="text-sm font-medium text-slate-100/90">
                      {dict.planner.onboarding.program.targetSemestersLabel ??
                        "Target semesters"}
                    </div>
                    <Input
                      type="number"
                      min={1}
                      max={20}
                      value={targetSemesters}
                      onChange={(e) => setTargetSemesters(Number(e.target.value))}
                      className="
                        bg-[#0b1220]
                        border-white/15
                        text-slate-100
                        placeholder:text-slate-400/70
                        focus-visible:ring-teal-400/30
                      "
                    />
                    <div className="text-xs text-slate-300/70">
                      {dict.planner.onboarding.program.targetSemestersHelp ??
                        "Used to cap the planned semesters."}
                    </div>
                  </div>

                  {/* Footer */}
                  <div className="flex items-center justify-between gap-4 pt-2">
                    <div className="text-sm text-red-400">
                      {setProgram.isError ? (setProgram.error as Error).message : null}
                    </div>

                    <motion.div
                      whileHover={canSubmit ? { y: -1 } : undefined}
                      whileTap={canSubmit ? { scale: 0.98 } : undefined}
                    >
                      <Button
                        disabled={!canSubmit}
                        onClick={() =>
                          setProgram.mutate({
                            program_code: programCode,
                            starting_semester: startingSemester,
                            ...(Number.isFinite(targetSemesters)
                              ? { target_semesters: targetSemesters }
                              : {}),
                            
                            ...(matriculation.trim()
                              ? { matriculation_number: matriculation.trim() }
                              : {}),
                          })
                        }
                        className="
                          bg-teal-500/15 hover:bg-teal-500/20
                          border border-teal-400/20
                          text-teal-50
                          disabled:opacity-50
                        "
                      >
                        {setProgram.isPending ? dict.planner.saving : dict.planner.continue}
                      </Button>
                    </motion.div>
                  </div>
                </div>
              </div>
          </GlowCardContent>
        </GlowCard>

  );
}
