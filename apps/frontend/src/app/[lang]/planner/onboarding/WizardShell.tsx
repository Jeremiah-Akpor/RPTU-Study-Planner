"use client";

import * as React from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import type { Dict } from "@/app/i18n/types";
import { Check } from "lucide-react";

type WizardShellProps = {
  stepKey: string; // e.g. "accept_terms"
  dict: Dict;
  children: React.ReactNode;
  showStepDots?: boolean;
};

/** Stepper like the screenshot: circles + connecting line */
function StepperBar({
  stepKey,
  dict,
}: {
  stepKey: string;
  dict: Dict;
}) {
  const stepKeyNorm = (stepKey || "").toLowerCase();

  const steps = [
    { key: "accept_terms", label: dict.planner?.onboarding?.steps?.terms ?? "Terms" },
    { key: "choosing_program", label: dict.planner?.onboarding?.steps?.program ?? "Program" },
    { key: "choosing_specialization", label: dict.planner?.onboarding?.steps?.specialization ?? "Specialization" },
    { key: "choosing_specialization_modules", label: dict.planner?.onboarding?.steps?.specModules ?? "Spec Modules" },
    { key: "choosing_supplementary_modules", label: dict.planner?.onboarding?.steps?.suppModules ?? "Supplementary" },
  ];

  const currentIdx = Math.max(
    0,
    steps.findIndex((s) => s.key === stepKeyNorm)
  );

  return (
    <div className="mb-5">
      {/* Desktop stepper */}
      <div className="relative hidden md:flex items-center justify-between gap-3">
        {/* base line */}
        <div className="absolute left-0 right-0 top-1/2 -translate-y-1/2 h-[3px] rounded-full bg-white/10" />

        {/* progress line */}
        <div
          className="absolute left-0 top-1/2 -translate-y-1/2 h-[3px] rounded-full bg-teal-400/60 transition-all duration-300 ease-out"
          style={{
            width:
              steps.length <= 1
                ? "0%"
                : `${(currentIdx / (steps.length - 1)) * 100}%`,
          }}
        />

        {steps.map((s, idx) => {
          const done = idx < currentIdx;
          const current = idx === currentIdx;
          const upcoming = idx > currentIdx;

          return (
            <div key={s.key} className="relative z-10 flex flex-col items-center">
              {/* Circle */}
              <div
                className={[
                  "h-9 w-9 rounded-full flex items-center justify-center",
                  "border border-white/10 shadow-sm",
                  done
                    ? "bg-teal-400/60 text-white"
                    : current
                    ? "bg-teal-600 text-white ring-4 ring-teal-500/20"
                    : "bg-white/10 text-white/70",
                ].join(" ")}
                title={s.label}
              >
                {done ? (
                  <Check className="h-5 w-5" />
                ) : upcoming ? (
                  <span className="text-sm font-semibold">{idx + 1}</span>
                ) : (
                  <span className="text-sm font-semibold">{idx + 1}</span>
                )}
              </div>

              {/* Optional tiny label (hide if you want screenshot-only look) */}
              <div className="mt-2 text-[11px] text-white/55 max-w-[110px] text-center">
                {s.label}
              </div>
            </div>
          );
        })}
      </div>

      {/* Mobile stepper */}
      <div className="md:hidden flex items-center justify-between gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-full flex items-center justify-center bg-teal-500/30 text-white border border-teal-400/40">
            {currentIdx + 1}
          </div>
          <div>
            <div className="text-xs uppercase tracking-[0.2em] text-white/50">
              {dict.planner?.onboarding?.stepHint ?? "Step"}
            </div>
            <div className="text-sm font-semibold text-white/90">
              {steps[currentIdx]?.label ?? ""}
            </div>
          </div>
        </div>
        <div className="text-xs text-white/60">
          {currentIdx + 1}/{steps.length}
        </div>
      </div>
    </div>
  );
}

// function normalizeStepKey(s: string) {
//   return (s || "").toLowerCase();
// }

// function stepIndex(stepKeyRaw: string) {
//   const stepKey = normalizeStepKey(stepKeyRaw);

//   const steps = [
//     "accept_terms",
//     "choosing_program",
//     "choosing_specialization",
//     "choosing_specialization_modules",
//     "choosing_supplementary_modules",
//     "done",
//   ];

//   const idx = steps.indexOf(stepKey);
//   return { idx: Math.max(0, idx), total: steps.length };
// }

export function WizardShell({
  stepKey,
  dict,
  children,
  showStepDots = true,
}: WizardShellProps) {
  const reduceMotion = useReducedMotion();
//   const { idx, total } = stepIndex(stepKey);

  return (
    <div className="w-full px-4 py-10">
      <div className="mx-auto w-full max-w-5xl">
        {/* Optional top progress dots */}
        {showStepDots ? <StepperBar stepKey={stepKey} dict={dict} /> : null}


        {/* Animated step container */}
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={stepKey}
            initial={
              reduceMotion
                ? { opacity: 1 }
                : { opacity: 0, y: 10, filter: "blur(6px)" }
            }
            animate={
              reduceMotion
                ? { opacity: 1 }
                : { opacity: 1, y: 0, filter: "blur(0px)" }
            }
            exit={
              reduceMotion
                ? { opacity: 1 }
                : { opacity: 0, y: -10, filter: "blur(6px)" }
            }
            transition={
              reduceMotion
                ? { duration: 0 }
                : { duration: 0.22, ease: "easeOut" }
            }
          >
            {/* A consistent “frame” so each step feels like the same wizard */}

              {children}


            {/* Optional helper text slot (remove if you don't want it) */}
            <div className="mt-3 text-center text-xs text-white/50">
              {dict.planner?.onboarding?.stepHint ??
                "Tip: Your progress is saved automatically."}
            </div>
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
